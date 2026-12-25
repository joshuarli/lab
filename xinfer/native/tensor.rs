use super::{Arc, Evaluator, FloatValue, HostCapability, LoweredValue as V, RuntimeOp, TensorValue};
use std::ffi::{c_char, c_void};
use std::ptr::null_mut;
use std::sync::Once;
use std::thread::{self, ThreadId};

type Checked<T> = Result<T, Fault>;

pub(super) enum Fault {
    Rank, Shape, Size, Count, Nonfinite, Create, Mismatch, Stream, Add, Eval, Pending, Read, List, Handle, Owner, Thread, Closed, Operation,
}

impl Fault {
    pub(super) fn code(self) -> &'static str {
        match self {
            Self::Rank => "tensor-rank",
            Self::Shape => "tensor-shape",
            Self::Size => "tensor-size",
            Self::Count => "tensor-count",
            Self::Nonfinite => "tensor-nonfinite",
            Self::Create => "tensor-create",
            Self::Mismatch => "tensor-mismatch",
            Self::Stream => "tensor-stream",
            Self::Add => "tensor-add",
            Self::Eval => "tensor-eval",
            Self::Pending => "tensor-pending",
            Self::Read => "tensor-read",
            Self::List => "tensor-list",
            Self::Handle => "tensor-handle",
            Self::Owner => "tensor-owner",
            Self::Thread => "tensor-thread",
            Self::Closed => "tensor-closed",
            Self::Operation => "tensor-operation",
        }
    }
}

#[repr(C)]
#[derive(Clone, Copy)]
struct Array { ctx: *mut c_void }

#[repr(C)]
#[derive(Clone, Copy)]
struct Stream { ctx: *mut c_void }

// mlx-c 3a683463, mlx/c/array.h, stream.h, ops.h and error.h.
unsafe extern "C" {
    unsafe fn mlx_set_error_handler(handler: extern "C" fn(*const c_char, *mut c_void), data: *mut c_void,
                             dtor: Option<extern "C" fn(*mut c_void)>);
    unsafe fn mlx_array_new_data(data: *const c_void, shape: *const i32, dim: i32, dtype: i32) -> Array;
    unsafe fn mlx_array_free(array: Array) -> i32;
    unsafe fn mlx_default_cpu_stream_new() -> Stream;
    unsafe fn mlx_stream_free(stream: Stream) -> i32;
    unsafe fn mlx_add(out: *mut Array, left: Array, right: Array, stream: Stream) -> i32;
    unsafe fn mlx_array_eval(array: Array) -> i32;
    unsafe fn mlx_array_size(array: Array) -> usize;
    unsafe fn mlx_array_data_float32(array: Array) -> *const f32;
}

// MLX-C's default callback exits the process. The API returns status or null on failure.
extern "C" fn return_error(_: *const c_char, _: *mut c_void) {}

pub(super) struct Tensor {
    array: Array,
    owner: ThreadId,
    shape: Vec<i32>,
    ready: bool,
}

// SAFETY: the evaluator moves exclusively. Only the creating thread may access
// the CPU graph. Dropping an MLX-C array only releases its owning C++ reference.
unsafe impl Send for Tensor {}

impl Drop for Tensor {
    fn drop(&mut self) {
        // SAFETY: only this owner frees the MLX-C context. The graph retains its own inputs.
        unsafe { mlx_array_free(self.array); }
    }
}

impl Tensor {
    fn from_f32(dims: &[V], input: &[V]) -> Checked<Self> {
        if dims.is_empty() || dims.len() > 32 {
            return Err(Fault::Rank);
        }
        let mut shape = Vec::with_capacity(dims.len());
        let mut count = 1usize;
        for dim in dims {
            let V::Int(n) = dim else { return Err(Fault::Shape) };
            let size = i32::try_from(*n).ok().filter(|n| *n > 0).ok_or(Fault::Shape)?;
            count = count.checked_mul(size as usize).ok_or(Fault::Size)?;
            shape.push(size);
        }
        if count != input.len() {
            return Err(Fault::Count);
        }
        let data = input.iter().map(|v| match v {
            V::Float(x) if (x.0 as f32).is_finite() => Ok(x.0 as f32),
            _ => Err(Fault::Nonfinite),
        }).collect::<Checked<Vec<_>>>()?;
        static INIT: Once = Once::new();
        // SAFETY: the callback is process-static, never unwinds and owns no foreign data.
        INIT.call_once(|| unsafe { mlx_set_error_handler(return_error, null_mut(), None) });
        const MLX_FLOAT32: i32 = 10;
        // SAFETY: MLX-C copies both slices. Their lengths match the validated shape and rank.
        let array = unsafe {
            mlx_array_new_data(data.as_ptr().cast(), shape.as_ptr(), shape.len() as i32, MLX_FLOAT32)
        };
        if array.ctx.is_null() {
            return Err(Fault::Create);
        }
        Ok(Self { array, owner: thread::current().id(), shape, ready: false })
    }

    fn add(&self, rhs: &Self) -> Checked<Self> {
        if self.shape != rhs.shape {
            return Err(Fault::Mismatch);
        }
        // SAFETY: the stream is owned until the call returns. Both arrays are live borrows.
        unsafe {
            let stream = mlx_default_cpu_stream_new();
            if stream.ctx.is_null() {
                return Err(Fault::Stream);
            }
            let mut array = Array { ctx: null_mut() };
            let code = mlx_add(&raw mut array, self.array, rhs.array, stream);
            let released = mlx_stream_free(stream);
            if array.ctx.is_null() {
                return Err(Fault::Add);
            }
            let result = Self { array, owner: self.owner, shape: self.shape.clone(), ready: false };
            if code != 0 || released != 0 {
                return Err(Fault::Add);
            }
            Ok(result)
        }
    }

    fn eval(&mut self) -> Checked<()> {
        // SAFETY: the evaluator holds the only mutable borrow and the array is live.
        if unsafe { mlx_array_eval(self.array) } != 0 {
            return Err(Fault::Eval);
        }
        self.ready = true;
        Ok(())
    }

    fn read(&self) -> Checked<V> {
        if !self.ready {
            return Err(Fault::Pending);
        }
        let count = self.shape.iter().map(|&n| n as usize).product::<usize>();
        // SAFETY: construction and equal-shape addition produce contiguous FP32 storage.
        // Evaluation finished, the owner outlives this copy and no borrowed pointer escapes.
        let values = unsafe {
            let ptr = mlx_array_data_float32(self.array);
            if ptr.is_null() || !ptr.is_aligned() || mlx_array_size(self.array) != count {
                return Err(Fault::Read);
            }
            std::slice::from_raw_parts(ptr, count)
        };
        if !values.iter().all(|v| v.is_finite()) {
            return Err(Fault::Nonfinite);
        }
        Ok(V::List(values.iter().map(|&x| V::Float(FloatValue::new(f64::from(x)))).collect()))
    }
}

fn list(arg: Option<&V>) -> Checked<&[V]> {
    match arg {
        Some(V::List(items)) => Ok(items),
        Some(V::SharedList(items)) => Ok(items),
        _ => Err(Fault::List),
    }
}

impl Evaluator {
    fn tensor_index(&self, arg: Option<&V>) -> Checked<usize> {
        let Some(V::Tensor(handle)) = arg else { return Err(Fault::Handle) };
        if !Arc::ptr_eq(&handle.owner, &self.resource_owner) {
            return Err(Fault::Owner);
        }
        let index = usize::try_from(handle.id).ok().and_then(|id| id.checked_sub(1)).ok_or(Fault::Handle)?;
        match self.host_capabilities.get(&index).map(|owned| &owned.value) {
            Some(HostCapability::Tensor(tensor)) if tensor.owner == thread::current().id() => Ok(index),
            Some(HostCapability::Tensor(_)) => Err(Fault::Thread),
            _ => Err(Fault::Closed),
        }
    }

    fn tensor(&self, index: usize) -> Checked<&Tensor> {
        match &self.host_capabilities[&index].value {
            HostCapability::Tensor(tensor) => Ok(tensor),
            _ => Err(Fault::Handle),
        }
    }

    pub(super) fn tensor_call(&mut self, op: RuntimeOp, args: &[Option<V>]) -> Checked<V> {
        let arg = |i: usize| args.get(i).and_then(Option::as_ref);
        let tensor = match op {
            RuntimeOp::TensorFromF32 => Tensor::from_f32(list(arg(0))?, list(arg(1))?)?,
            RuntimeOp::TensorAdd => {
                let left = self.tensor(self.tensor_index(arg(0))?)?;
                let right = self.tensor(self.tensor_index(arg(1))?)?;
                left.add(right)?
            }
            RuntimeOp::TensorEval => {
                let index = self.tensor_index(arg(0))?;
                let owned = self.host_capabilities.get_mut(&index).ok_or(Fault::Closed)?;
                let HostCapability::Tensor(tensor) = &mut owned.value else { return Err(Fault::Handle) };
                tensor.eval()?;
                return Ok(V::Unit);
            }
            RuntimeOp::TensorRead => return self.tensor(self.tensor_index(arg(0))?)?.read(),
            RuntimeOp::TensorClose | RuntimeOp::TensorCloseIfOpen => {
                let index = match self.tensor_index(arg(0)) {
                    Err(Fault::Closed) if op == RuntimeOp::TensorCloseIfOpen => return Ok(V::Unit),
                    result => result?,
                };
                self.take_host_capability(index).ok_or(Fault::Closed)?;
                return Ok(V::Unit);
            }
            _ => return Err(Fault::Operation),
        };
        let id = self.push_host_capability(HostCapability::Tensor(tensor));
        Ok(V::Tensor(TensorValue { id, owner: Arc::clone(&self.resource_owner) }))
    }
}

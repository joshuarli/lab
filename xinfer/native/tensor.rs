use super::{Arc, Evaluator, FloatValue, HostCapability, LoweredValue as V, RuntimeOp, TensorValue};
use crate::map_key::MapKey;
use std::collections::{BTreeMap, BTreeSet};
use std::ffi::{CStr, CString, c_char, c_void};
use std::io::{Read, Seek, SeekFrom};
use std::os::fd::AsRawFd;
use std::ptr::null_mut;
use std::sync::{Once, OnceLock};
use std::thread::{self, ThreadId};

type Checked<T> = Result<T, Fault>;
type BinaryOp = unsafe extern "C" fn(*mut Array, Array, Array, Stream) -> i32;
type UnaryOp = unsafe extern "C" fn(*mut Array, Array, Stream) -> i32;

pub(super) enum Fault {
    Rank, Shape, Size, Count, Nonfinite, Create, Mismatch, Stream, Eval, Pending, Read, List, Handle, Owner, Thread, Closed,
    Device, Dtype, Buffer, Op, Axis, Slice, Mode,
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
            Self::Eval => "tensor-eval",
            Self::Pending => "tensor-pending",
            Self::Read => "tensor-read",
            Self::List => "tensor-list",
            Self::Handle => "tensor-handle",
            Self::Owner => "tensor-owner",
            Self::Thread => "tensor-thread",
            Self::Closed => "tensor-closed",
            Self::Device => "tensor-device",
            Self::Dtype => "tensor-dtype",
            Self::Buffer => "tensor-buffer",
            Self::Op => "tensor-op",
            Self::Axis => "tensor-axis",
            Self::Slice => "tensor-slice",
            Self::Mode => "tensor-mode",
        }
    }
}

#[repr(C)]
#[derive(Clone, Copy)]
struct Array { ctx: *mut c_void }

#[repr(C)]
#[derive(Clone, Copy)]
struct Stream { ctx: *mut c_void }

#[repr(C)]
#[derive(Clone, Copy)]
struct Closure { ctx: *mut c_void }

#[repr(C)]
#[derive(Clone, Copy)]
struct VectorArray { ctx: *mut c_void }

#[repr(C)]
#[derive(Clone, Copy)]
struct DeviceHandle { ctx: *mut c_void }

#[repr(C)]
#[derive(Clone, Copy)]
struct OptionalInt { value: i32, has_value: bool }

#[repr(C)]
#[derive(Clone, Copy)]
struct OptionalDtype { value: i32, has_value: bool }

#[repr(C)]
#[derive(Clone, Copy)]
struct OptionalFloat { value: f32, has_value: bool }

#[repr(C)]
#[derive(Clone, Copy)]
struct MapStringToArray { ctx: *mut c_void }

#[repr(C)]
#[derive(Clone, Copy)]
struct MapStringToString { ctx: *mut c_void }

#[repr(C)]
#[derive(Clone, Copy)]
struct MapIterator { ctx: *mut c_void, map_ctx: *mut c_void }

// mlx-c 3a683463, mlx/c/array.h, stream.h, ops.h, fast.h, vector.h and error.h.
unsafe extern "C" {
    unsafe fn mlx_set_error_handler(handler: extern "C" fn(*const c_char, *mut c_void), data: *mut c_void,
                             dtor: Option<extern "C" fn(*mut c_void)>);
    unsafe fn mlx_set_cache_limit(previous: *mut usize, limit: usize) -> i32;
    unsafe fn mlx_array_new_data(data: *const c_void, shape: *const i32, dim: i32, dtype: i32) -> Array;
    unsafe fn mlx_array_free(array: Array) -> i32;
    unsafe fn mlx_array_size(array: Array) -> usize;
    unsafe fn mlx_array_ndim(array: Array) -> usize;
    unsafe fn mlx_array_shape(array: Array) -> *const i32;
    unsafe fn mlx_array_strides(array: Array) -> *const usize;
    unsafe fn mlx_array_dtype(array: Array) -> i32;
    unsafe fn mlx_array_data_float32(array: Array) -> *const f32;
    unsafe fn mlx_array_data_uint32(array: Array) -> *const u32;
    unsafe fn mlx_array_data_bfloat16(array: Array) -> *const u16;
    unsafe fn mlx_default_cpu_stream_new() -> Stream;
    unsafe fn mlx_default_gpu_stream_new() -> Stream;
    unsafe fn mlx_stream_free(stream: Stream) -> i32;
    unsafe fn mlx_stream_get_device(device: *mut DeviceHandle, stream: Stream) -> i32;
    unsafe fn mlx_device_get_type(kind: *mut i32, device: DeviceHandle) -> i32;
    unsafe fn mlx_device_free(device: DeviceHandle) -> i32;
    unsafe fn mlx_synchronize(stream: Stream) -> i32;
    unsafe fn mlx_add(out: *mut Array, left: Array, right: Array, stream: Stream) -> i32;
    unsafe fn mlx_subtract(out: *mut Array, left: Array, right: Array, stream: Stream) -> i32;
    unsafe fn mlx_multiply(out: *mut Array, left: Array, right: Array, stream: Stream) -> i32;
    unsafe fn mlx_divide(out: *mut Array, left: Array, right: Array, stream: Stream) -> i32;
    unsafe fn mlx_matmul(out: *mut Array, left: Array, right: Array, stream: Stream) -> i32;
    unsafe fn mlx_negative(out: *mut Array, input: Array, stream: Stream) -> i32;
    unsafe fn mlx_exp(out: *mut Array, input: Array, stream: Stream) -> i32;
    unsafe fn mlx_log(out: *mut Array, input: Array, stream: Stream) -> i32;
    unsafe fn mlx_sqrt(out: *mut Array, input: Array, stream: Stream) -> i32;
    unsafe fn mlx_rsqrt(out: *mut Array, input: Array, stream: Stream) -> i32;
    unsafe fn mlx_repeat_axis(out: *mut Array, input: Array, repeats: i32, axis: i32, stream: Stream) -> i32;
    unsafe fn mlx_tanh(out: *mut Array, input: Array, stream: Stream) -> i32;
    unsafe fn mlx_sigmoid(out: *mut Array, input: Array, stream: Stream) -> i32;
    unsafe fn mlx_sum_axis(out: *mut Array, input: Array, axis: i32, keepdims: bool, stream: Stream) -> i32;
    unsafe fn mlx_max_axis(out: *mut Array, input: Array, axis: i32, keepdims: bool, stream: Stream) -> i32;
    unsafe fn mlx_argmax_axis(out: *mut Array, input: Array, axis: i32, keepdims: bool, stream: Stream) -> i32;
    unsafe fn mlx_astype(out: *mut Array, input: Array, dtype: i32, stream: Stream) -> i32;
    unsafe fn mlx_reshape(out: *mut Array, input: Array, shape: *const i32, count: usize, stream: Stream) -> i32;
    unsafe fn mlx_transpose_axes(out: *mut Array, input: Array, axes: *const i32, count: usize, stream: Stream) -> i32;
    unsafe fn mlx_broadcast_to(out: *mut Array, input: Array, shape: *const i32, count: usize, stream: Stream) -> i32;
    unsafe fn mlx_slice(out: *mut Array, input: Array, start: *const i32, start_count: usize, stop: *const i32, stop_count: usize,
                        strides: *const i32, stride_count: usize, stream: Stream) -> i32;
    unsafe fn mlx_slice_update(out: *mut Array, src: Array, update: Array, start: *const i32, start_count: usize,
                               stop: *const i32, stop_count: usize, strides: *const i32, stride_count: usize, stream: Stream) -> i32;
    unsafe fn mlx_zeros(out: *mut Array, shape: *const i32, shape_num: usize, dtype: i32, stream: Stream) -> i32;
    unsafe fn mlx_vector_array_new_data(data: *const Array, size: usize) -> VectorArray;
    unsafe fn mlx_vector_array_free(vector: VectorArray) -> i32;
    unsafe fn mlx_concatenate_axis(out: *mut Array, arrays: VectorArray, axis: i32, stream: Stream) -> i32;
    unsafe fn mlx_take_axis(out: *mut Array, input: Array, indices: Array, axis: i32, stream: Stream) -> i32;
    unsafe fn mlx_dequantize(out: *mut Array, weight: Array, scales: Array, biases: Array,
                             group_size: OptionalInt, bits: OptionalInt, mode: *const c_char, global_scale: Array,
                             dtype: OptionalDtype, stream: Stream) -> i32;
    unsafe fn mlx_quantized_matmul(out: *mut Array, x: Array, weight: Array, scales: Array, biases: Array,
                                   transpose: bool, group_size: OptionalInt, bits: OptionalInt, mode: *const c_char,
                                   stream: Stream) -> i32;
    unsafe fn mlx_fast_scaled_dot_product_attention(out: *mut Array, queries: Array, keys: Array, values: Array,
                                                    scale: f32, window_size: i32, mask_mode: *const c_char, mask: Array,
                                                    sinks: Array, force_fused: bool, stream: Stream) -> i32;
    unsafe fn mlx_fast_rope(out: *mut Array, input: Array, dims: i32, traditional: bool, base: OptionalFloat,
                            scale: f32, offset: i32, freqs: Array, stream: Stream) -> i32;
    unsafe fn mlx_fast_rms_norm(out: *mut Array, input: Array, weight: Array, eps: f32, stream: Stream) -> i32;
    unsafe fn mlx_array_eval(array: Array) -> i32;
    unsafe fn mlx_async_eval(outputs: VectorArray) -> i32;
    unsafe fn mlx_closure_new_func_payload(fun: extern "C" fn(*mut VectorArray, VectorArray, *mut c_void) -> i32,
                                            payload: *mut c_void, dtor: Option<extern "C" fn(*mut c_void)>) -> Closure;
    unsafe fn mlx_closure_free(closure: Closure) -> i32;
    unsafe fn mlx_compile(res: *mut Closure, fun: Closure, shapeless: bool) -> i32;
    unsafe fn mlx_closure_apply(res: *mut VectorArray, cls: Closure, input: VectorArray) -> i32;
    unsafe fn mlx_vector_array_get(res: *mut Array, vec: VectorArray, index: usize) -> i32;
    unsafe fn mlx_copy(out: *mut Array, input: Array, stream: Stream) -> i32;
    unsafe fn mlx_load_safetensors(arrays: *mut MapStringToArray, metadata: *mut MapStringToString,
                                   file: *const c_char, stream: Stream) -> i32;
    unsafe fn mlx_map_string_to_array_free(map: MapStringToArray) -> i32;
    unsafe fn mlx_map_string_to_string_free(map: MapStringToString) -> i32;
    unsafe fn mlx_map_string_to_array_iterator_new(map: MapStringToArray) -> MapIterator;
    unsafe fn mlx_map_string_to_array_iterator_free(iterator: MapIterator) -> i32;
    unsafe fn mlx_map_string_to_array_iterator_next(key: *mut *const c_char, value: *mut Array,
                                                    iterator: MapIterator) -> i32;
}

const MLX_UINT32: i32 = 3;
const MLX_INT32: i32 = 7;
const MLX_FLOAT16: i32 = 9;
const MLX_FLOAT32: i32 = 10;
const MLX_BFLOAT16: i32 = 12;
// MLX-C's default callback exits the process. The API returns status or null on failure.
extern "C" fn return_error(message: *const c_char, _: *mut c_void) {
    if std::env::var_os("XINFER_TENSOR_DEBUG").is_some() && !message.is_null() {
        // SAFETY: MLX passes a NUL-terminated C string owned by the caller.
        if let Ok(text) = unsafe { CStr::from_ptr(message) }.to_str() {
            eprintln!("mlx error: {text}");
        }
    }
}

fn dtype_from(name: &str) -> Checked<i32> {
    match name {
        "u32" => Ok(MLX_UINT32),
        "f16" => Ok(MLX_FLOAT16),
        "f32" => Ok(MLX_FLOAT32),
        "bf16" => Ok(MLX_BFLOAT16),
        _ => Err(Fault::Dtype),
    }
}

fn dtype_name(dtype: i32) -> &'static str {
    match dtype {
        MLX_UINT32 => "u32",
        MLX_INT32 => "i32",
        MLX_FLOAT16 => "f16",
        MLX_FLOAT32 => "f32",
        MLX_BFLOAT16 => "bf16",
        _ => "other",
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Device { Cpu, Gpu }

impl Device {
    fn parse(name: &str) -> Checked<Self> {
        match name {
            "cpu" => Ok(Self::Cpu),
            "gpu" => Ok(Self::Gpu),
            _ => Err(Fault::Device),
        }
    }

    fn name(self) -> &'static str {
        match self {
            Self::Cpu => "cpu",
            Self::Gpu => "gpu",
        }
    }
}

/// Upper bound for MLX's free-buffer cache. Chunked prefill concatenates KV caches whose size
/// grows every chunk, so the freed buffers no longer fit the next allocation and the cache would
/// otherwise accumulate up to the device memory limit (a 128K prefill on a 48 GB host reached the
/// 49 GB limit with a ~2 GB live set). Bounding it keeps the process footprint near the live set.
const MLX_CACHE_LIMIT_BYTES: usize = 2 * 1024 * 1024 * 1024;

fn init_mlx() {
    static INIT: Once = Once::new();
    // SAFETY: the callback is process-static, never unwinds and owns no foreign data; the cache
    // limit call only stores a number in the MLX allocator.
    INIT.call_once(|| unsafe {
        mlx_set_error_handler(return_error, null_mut(), None);
        let mut previous: usize = 0;
        mlx_set_cache_limit(&raw mut previous, MLX_CACHE_LIMIT_BYTES);
    });
}

/// Centered RMSNorm arithmetic shared by the compiled GPU path and the direct CPU path:
/// `x * rsqrt(mean(x^2) + eps) * (1 + weight)` in f32, cast back to x's dtype. Same op sequence
/// as the XSH-side manual chain; on GPU it runs inside `mlx_compile` so MLX fuses the elementwise
/// tail the way the donor's `@mx.compile` function does (the manual chain was 16 graph nodes per
/// norm and 4x slower on prefill). CPU skips compile: MLX's CPU compile shells out to g++ at
/// runtime, which the sandboxed gates forbid.
/// SAFETY: all four arrays must be live tensors on `device`.
unsafe fn centered_rms_norm_arrays(arrays: &[Array; 4], device: Device) -> Checked<Array> {
    let owner = thread::current().id();
    // Borrowed views: ManuallyDrop keeps the caller-owned arrays from being freed here.
    let x = std::mem::ManuallyDrop::new(Tensor { array: arrays[0], owner, device, ready: false });
    let weight = std::mem::ManuallyDrop::new(Tensor { array: arrays[1], owner, device, ready: false });
    let ones = std::mem::ManuallyDrop::new(Tensor { array: arrays[2], owner, device, ready: false });
    let eps = std::mem::ManuallyDrop::new(Tensor { array: arrays[3], owner, device, ready: false });
    let dtype = x.dtype();
    let shape = x.shape();
    let rank = shape.len();
    let last = *shape.last().ok_or(Fault::Rank)?;
    if last == 0 {
        return Err(Fault::Shape);
    }
    let mut inv_shape: Vec<i32> = shape[..rank - 1].iter().map(|&d| d as i32).collect();
    inv_shape.push(1);
    let inv_n = 1.0f32 / last as f32;
    let inv_shape_ptr = inv_shape;
    with_stream(device, |s| -> Checked<Array> {
        // SAFETY: the inputs are live arrays on this device; each partial is freed on error.
        unsafe {
            let scale_arr = mlx_array_new_data((&raw const inv_n).cast(), [1i32].as_ptr(), 1, MLX_FLOAT32);
            if scale_arr.ctx.is_null() {
                return Err(Fault::Create);
            }
            let mut x32 = Array { ctx: null_mut() };
            let mut sq = Array { ctx: null_mut() };
            let mut summed = Array { ctx: null_mut() };
            let mut mean = Array { ctx: null_mut() };
            let mut var = Array { ctx: null_mut() };
            let mut inv = Array { ctx: null_mut() };
            let mut inv_r = Array { ctx: null_mut() };
            let mut base = Array { ctx: null_mut() };
            let mut weight32 = Array { ctx: null_mut() };
            let mut gain = Array { ctx: null_mut() };
            let mut out32 = Array { ctx: null_mut() };
            let mut out = Array { ctx: null_mut() };
            let mut status = 0;
            if mlx_astype(&raw mut x32, x.array, MLX_FLOAT32, s) != 0 { status = 1; }
            if status == 0 && mlx_multiply(&raw mut sq, x32, x32, s) != 0 { status = 1; }
            if status == 0 && mlx_sum_axis(&raw mut summed, sq, (rank - 1) as i32, false, s) != 0 { status = 1; }
            if status == 0 && mlx_multiply(&raw mut mean, summed, scale_arr, s) != 0 { status = 1; }
            if status == 0 && mlx_add(&raw mut var, mean, eps.array, s) != 0 { status = 1; }
            if status == 0 && mlx_rsqrt(&raw mut inv, var, s) != 0 { status = 1; }
            if status == 0 && mlx_reshape(&raw mut inv_r, inv, inv_shape_ptr.as_ptr(), rank, s) != 0 { status = 1; }
            if status == 0 && mlx_multiply(&raw mut base, x32, inv_r, s) != 0 { status = 1; }
            if status == 0 && mlx_astype(&raw mut weight32, weight.array, MLX_FLOAT32, s) != 0 { status = 1; }
            if status == 0 && mlx_add(&raw mut gain, weight32, ones.array, s) != 0 { status = 1; }
            if status == 0 && mlx_multiply(&raw mut out32, base, gain, s) != 0 { status = 1; }
            if status == 0 && mlx_astype(&raw mut out, out32, dtype, s) != 0 { status = 1; }
            for a in [x32, sq, summed, mean, var, inv, inv_r, base, weight32, gain, out32, scale_arr] {
                if !a.ctx.is_null() {
                    let _ = mlx_array_free(a);
                }
            }
            if status != 0 || out.ctx.is_null() {
                if !out.ctx.is_null() {
                    let _ = mlx_array_free(out);
                }
                return Err(Fault::Op);
            }
            Ok(out)
        }
    })?
}

extern "C" fn centered_rms_norm_closure(res: *mut VectorArray, inputs: VectorArray, payload: *mut c_void) -> i32 {
    // SAFETY: payload is the leaked Box<Device> created by compiled_centered.
    let device = *unsafe { &*(payload as *const Device) };
    let run = std::panic::catch_unwind(|| -> Checked<()> {
        let mut arrays = [Array { ctx: null_mut() }; 4];
        for (i, slot) in arrays.iter_mut().enumerate() {
            // SAFETY: arrays is writable and inputs is a live vector of four arrays.
            if unsafe { mlx_vector_array_get(slot, inputs, i) } != 0 {
                return Err(Fault::Op);
            }
        }
        // SAFETY: the four handles were just taken from the live input vector on this device.
        let out = unsafe { centered_rms_norm_arrays(&arrays, device) }?;
        // Array is Copy: the output handle is placed in the result vector and no drop runs here.
        unsafe { *res = mlx_vector_array_new_data(&raw const out, 1); }
        Ok(())
    });
    match run {
        Ok(Ok(())) => 0,
        _ => 1,
    }
}

extern "C" fn centered_rms_norm_payload_drop(payload: *mut c_void) {
    // SAFETY: payload was created by Box::into_raw in compiled_in.
    drop(unsafe { Box::from_raw(payload as *mut Device) });
}

static CENTERED_CPU: OnceLock<usize> = OnceLock::new();
static CENTERED_GPU: OnceLock<usize> = OnceLock::new();
static RMS_CPU: OnceLock<usize> = OnceLock::new();
static RMS_GPU: OnceLock<usize> = OnceLock::new();
static PREPARE_CPU: OnceLock<usize> = OnceLock::new();
static PREPARE_GPU: OnceLock<usize> = OnceLock::new();
static FINISH_CPU: OnceLock<usize> = OnceLock::new();
static FINISH_GPU: OnceLock<usize> = OnceLock::new();

/// The compiled closure for a device, built once per process into `slot`. The raw context pointer
/// is kept as a usize because the evaluator runs on one thread; MLX's compile cache lives in the
/// closure.
fn compiled_in(slot: &'static OnceLock<usize>, fun: extern "C" fn(*mut VectorArray, VectorArray, *mut c_void) -> i32,
               device: Device) -> Checked<Closure> {
    let stored = *slot.get_or_init(|| {
        // SAFETY: the payload owns a Box<Device>; the closure is freed after compile, the compiled
        // closure takes over the traced function. Any failure stores 0 and falls back to Err.
        unsafe {
            let payload = Box::into_raw(Box::new(device)).cast::<c_void>();
            let fun = mlx_closure_new_func_payload(fun, payload, Some(centered_rms_norm_payload_drop));
            if fun.ctx.is_null() {
                return 0;
            }
            let mut compiled = Closure { ctx: null_mut() };
            let code = mlx_compile(&raw mut compiled, fun, false);
            let _ = mlx_closure_free(fun);
            if code != 0 || compiled.ctx.is_null() {
                return 0;
            }
            compiled.ctx as usize
        }
    });
    if stored == 0 {
        return Err(Fault::Op);
    }
    Ok(Closure { ctx: stored as *mut c_void })
}

fn compiled_centered(device: Device) -> Checked<Closure> {
    let slot = match device {
        Device::Cpu => &CENTERED_CPU,
        Device::Gpu => &CENTERED_GPU,
    };
    compiled_in(slot, centered_rms_norm_closure, device)
}

fn compiled_rms(device: Device) -> Checked<Closure> {
    let slot = match device {
        Device::Cpu => &RMS_CPU,
        Device::Gpu => &RMS_GPU,
    };
    compiled_in(slot, rms_norm_compiled_closure, device)
}

fn compiled_prepare(device: Device) -> Checked<Closure> {
    let slot = match device {
        Device::Cpu => &PREPARE_CPU,
        Device::Gpu => &PREPARE_GPU,
    };
    compiled_in(slot, prepare_mlp_closure, device)
}

fn compiled_finish(device: Device) -> Checked<Closure> {
    let slot = match device {
        Device::Cpu => &FINISH_CPU,
        Device::Gpu => &FINISH_GPU,
    };
    compiled_in(slot, finish_mlp_closure, device)
}

/// Plain RMSNorm in f32, cast back to x's dtype: `x * rsqrt(mean(x^2) + eps)`. Same op sequence
/// as the XSH-side manual chain (q/k norms), run inside `mlx_compile` on GPU so the elementwise
/// tail is fused; CPU runs the direct chain (MLX's CPU compile shells out to g++).
/// SAFETY: both arrays must be live tensors on `device`.
unsafe fn rms_norm_compiled_arrays(arrays: &[Array; 2], device: Device) -> Checked<Array> {
    let owner = thread::current().id();
    let x = std::mem::ManuallyDrop::new(Tensor { array: arrays[0], owner, device, ready: false });
    let eps = std::mem::ManuallyDrop::new(Tensor { array: arrays[1], owner, device, ready: false });
    let dtype = x.dtype();
    let shape = x.shape();
    let rank = shape.len();
    let last = *shape.last().ok_or(Fault::Rank)?;
    if last == 0 {
        return Err(Fault::Shape);
    }
    let mut inv_shape: Vec<i32> = shape[..rank - 1].iter().map(|&d| d as i32).collect();
    inv_shape.push(1);
    let inv_n = 1.0f32 / last as f32;
    with_stream(device, |s| -> Checked<Array> {
        // SAFETY: the inputs are live arrays on this device; each partial is freed on error.
        unsafe {
            let scale_arr = mlx_array_new_data((&raw const inv_n).cast(), [1i32].as_ptr(), 1, MLX_FLOAT32);
            if scale_arr.ctx.is_null() {
                return Err(Fault::Create);
            }
            let mut x32 = Array { ctx: null_mut() };
            let mut sq = Array { ctx: null_mut() };
            let mut summed = Array { ctx: null_mut() };
            let mut mean = Array { ctx: null_mut() };
            let mut var = Array { ctx: null_mut() };
            let mut inv = Array { ctx: null_mut() };
            let mut inv_r = Array { ctx: null_mut() };
            let mut base = Array { ctx: null_mut() };
            let mut out = Array { ctx: null_mut() };
            let mut status = 0;
            if mlx_astype(&raw mut x32, x.array, MLX_FLOAT32, s) != 0 { status = 1; }
            if status == 0 && mlx_multiply(&raw mut sq, x32, x32, s) != 0 { status = 1; }
            if status == 0 && mlx_sum_axis(&raw mut summed, sq, (rank - 1) as i32, false, s) != 0 { status = 1; }
            if status == 0 && mlx_multiply(&raw mut mean, summed, scale_arr, s) != 0 { status = 1; }
            if status == 0 && mlx_add(&raw mut var, mean, eps.array, s) != 0 { status = 1; }
            if status == 0 && mlx_rsqrt(&raw mut inv, var, s) != 0 { status = 1; }
            if status == 0 && mlx_reshape(&raw mut inv_r, inv, inv_shape.as_ptr(), rank, s) != 0 { status = 1; }
            if status == 0 && mlx_multiply(&raw mut base, x32, inv_r, s) != 0 { status = 1; }
            if status == 0 && mlx_astype(&raw mut out, base, dtype, s) != 0 { status = 1; }
            for a in [x32, sq, summed, mean, var, inv, inv_r, base, scale_arr] {
                if !a.ctx.is_null() {
                    let _ = mlx_array_free(a);
                }
            }
            if status != 0 || out.ctx.is_null() {
                if !out.ctx.is_null() {
                    let _ = mlx_array_free(out);
                }
                return Err(Fault::Op);
            }
            Ok(out)
        }
    })?
}

extern "C" fn rms_norm_compiled_closure(res: *mut VectorArray, inputs: VectorArray, payload: *mut c_void) -> i32 {
    // SAFETY: payload is the leaked Box<Device> created by compiled_rms.
    let device = *unsafe { &*(payload as *const Device) };
    let run = std::panic::catch_unwind(|| -> Checked<()> {
        let mut arrays = [Array { ctx: null_mut() }; 2];
        for (i, slot) in arrays.iter_mut().enumerate() {
            // SAFETY: arrays is writable and inputs is a live vector of two arrays.
            if unsafe { mlx_vector_array_get(slot, inputs, i) } != 0 {
                return Err(Fault::Op);
            }
        }
        // SAFETY: the two handles were just taken from the live input vector on this device.
        let out = unsafe { rms_norm_compiled_arrays(&arrays, device) }?;
        // Array is Copy: the output handle is placed in the result vector and no drop runs here.
        unsafe { *res = mlx_vector_array_new_data(&raw const out, 1); }
        Ok(())
    });
    match run {
        Ok(Ok(())) => 0,
        _ => 1,
    }
}

/// The donor's compiled `_prepare_mlp_input` in arrays: residual [0], attention output [1],
/// post-attention weight [2], pre-feedforward weight [3], ones [4], post eps [5], feedforward eps
/// [6]. Returns (residual + centered(attn), centered(that)).
/// SAFETY: all seven arrays must be live tensors on `device`.
unsafe fn prepare_mlp_arrays(arrays: &[Array; 7], device: Device) -> Checked<(Array, Array)> {
    // SAFETY: the caller guarantees all seven arrays are live on this device.
    let norm1 = unsafe { centered_rms_norm_arrays(&[arrays[1], arrays[2], arrays[4], arrays[5]], device) }?;
    let mut hidden = Array { ctx: null_mut() };
    let added = with_stream(device, |s| {
        // SAFETY: residual and norm1 are live arrays on this device.
        unsafe { mlx_add(&raw mut hidden, arrays[0], norm1, s) }
    });
    // SAFETY: norm1 is a local intermediate, freed once after the add.
    unsafe { mlx_array_free(norm1); }
    let code = match added {
        Ok(code) => code,
        Err(_) => {
            if !hidden.ctx.is_null() {
                // SAFETY: the failed call returned this owned wrapper.
                unsafe { mlx_array_free(hidden); }
            }
            return Err(Fault::Op);
        }
    };
    if code != 0 || hidden.ctx.is_null() {
        if !hidden.ctx.is_null() {
            // SAFETY: the failed call returned this owned wrapper.
            unsafe { mlx_array_free(hidden); }
        }
        return Err(Fault::Op);
    }
    let second = [hidden, arrays[3], arrays[4], arrays[6]];
    // SAFETY: hidden and the weight/ones/eps arrays are live on this device.
    let mlp_in = match unsafe { centered_rms_norm_arrays(&second, device) } {
        Ok(out) => out,
        Err(fault) => {
            // SAFETY: hidden is owned here and not returned on this error path.
            unsafe { mlx_array_free(hidden); }
            return Err(fault);
        }
    };
    Ok((hidden, mlp_in))
}

/// The donor's compiled `_finish_mlp` in arrays: residual [0], mlp output [1], post-feedforward
/// weight [2], ones [3], eps [4]. Returns residual + centered(mlp output).
/// SAFETY: all five arrays must be live tensors on `device`.
unsafe fn finish_mlp_arrays(arrays: &[Array; 5], device: Device) -> Checked<Array> {
    // SAFETY: the caller guarantees all five arrays are live on this device.
    let norm = unsafe { centered_rms_norm_arrays(&[arrays[1], arrays[2], arrays[3], arrays[4]], device) }?;
    let mut out = Array { ctx: null_mut() };
    let added = with_stream(device, |s| {
        // SAFETY: residual and norm are live arrays on this device.
        unsafe { mlx_add(&raw mut out, arrays[0], norm, s) }
    });
    // SAFETY: norm is a local intermediate, freed once after the add.
    unsafe { mlx_array_free(norm); }
    let code = match added {
        Ok(code) => code,
        Err(_) => {
            if !out.ctx.is_null() {
                // SAFETY: the failed call returned this owned wrapper.
                unsafe { mlx_array_free(out); }
            }
            return Err(Fault::Op);
        }
    };
    if code != 0 || out.ctx.is_null() {
        if !out.ctx.is_null() {
            // SAFETY: the failed call returned this owned wrapper.
            unsafe { mlx_array_free(out); }
        }
        return Err(Fault::Op);
    }
    Ok(out)
}

extern "C" fn prepare_mlp_closure(res: *mut VectorArray, inputs: VectorArray, payload: *mut c_void) -> i32 {
    // SAFETY: payload is the leaked Box<Device> created by compiled_in.
    let device = *unsafe { &*(payload as *const Device) };
    let run = std::panic::catch_unwind(|| -> Checked<()> {
        let mut arrays = [Array { ctx: null_mut() }; 7];
        for (i, slot) in arrays.iter_mut().enumerate() {
            // SAFETY: arrays is writable and inputs is a live vector of seven arrays.
            if unsafe { mlx_vector_array_get(slot, inputs, i) } != 0 {
                return Err(Fault::Op);
            }
        }
        // SAFETY: the seven handles were just taken from the live input vector on this device.
        let (hidden, mlp_in) = unsafe { prepare_mlp_arrays(&arrays, device) }?;
        let outputs = [hidden, mlp_in];
        // Array is Copy: both output handles are placed in the result vector and no drop runs here.
        unsafe { *res = mlx_vector_array_new_data(outputs.as_ptr(), outputs.len()); }
        Ok(())
    });
    match run {
        Ok(Ok(())) => 0,
        _ => 1,
    }
}

extern "C" fn finish_mlp_closure(res: *mut VectorArray, inputs: VectorArray, payload: *mut c_void) -> i32 {
    // SAFETY: payload is the leaked Box<Device> created by compiled_in.
    let device = *unsafe { &*(payload as *const Device) };
    let run = std::panic::catch_unwind(|| -> Checked<()> {
        let mut arrays = [Array { ctx: null_mut() }; 5];
        for (i, slot) in arrays.iter_mut().enumerate() {
            // SAFETY: arrays is writable and inputs is a live vector of five arrays.
            if unsafe { mlx_vector_array_get(slot, inputs, i) } != 0 {
                return Err(Fault::Op);
            }
        }
        // SAFETY: the five handles were just taken from the live input vector on this device.
        let out = unsafe { finish_mlp_arrays(&arrays, device) }?;
        // Array is Copy: the output handle is placed in the result vector and no drop runs here.
        unsafe { *res = mlx_vector_array_new_data(&raw const out, 1); }
        Ok(())
    });
    match run {
        Ok(Ok(())) => 0,
        _ => 1,
    }
}

fn with_stream<R>(device: Device, f: impl FnOnce(Stream) -> R) -> Checked<R> {
    init_mlx();
    // SAFETY: the stream wrapper is owned until freed below and every call receives it live.
    let stream = unsafe {
        match device {
            Device::Cpu => mlx_default_cpu_stream_new(),
            Device::Gpu => mlx_default_gpu_stream_new(),
        }
    };
    if stream.ctx.is_null() {
        return Err(Fault::Stream);
    }
    // SAFETY: the stream wrapper is live; the device handle is local and freed below.
    let mut handle = DeviceHandle { ctx: null_mut() };
    let mut kind: i32 = -1;
    let examined = unsafe {
        let got = mlx_stream_get_device(&raw mut handle, stream);
        if got != 0 || handle.ctx.is_null() {
            false
        } else {
            let typed = mlx_device_get_type(&raw mut kind, handle) == 0;
            let freed = mlx_device_free(handle) == 0;
            typed && freed
        }
    };
    let expected = match device {
        Device::Cpu => 0,
        Device::Gpu => 1,
    };
    if !examined || kind != expected {
        // SAFETY: the stream wrapper is freed once on this failure path.
        unsafe { mlx_stream_free(stream); }
        return Err(Fault::Stream);
    }
    let value = f(stream);
    // SAFETY: the wrapper is live and freed once; graph primitives keep their own stream values.
    let freed = unsafe { mlx_stream_free(stream) };
    if freed != 0 {
        return Err(Fault::Stream);
    }
    Ok(value)
}

pub(super) struct Tensor {
    array: Array,
    owner: ThreadId,
    device: Device,
    ready: bool,
}

// SAFETY: the evaluator moves exclusively. Only the creating thread may run operations on the CPU or GPU
// graph; dropping an MLX-C array only releases its owning C++ reference.
unsafe impl Send for Tensor {}

impl Drop for Tensor {
    fn drop(&mut self) {
        // SAFETY: only this owner frees the MLX-C context. The graph retains its own inputs.
        unsafe { mlx_array_free(self.array); }
    }
}

impl Tensor {
    fn parse_shape(dims: &[V]) -> Checked<Vec<usize>> {
        if dims.is_empty() || dims.len() > 32 {
            return Err(Fault::Rank);
        }
        let mut shape = Vec::with_capacity(dims.len());
        for dim in dims {
            let V::Int(n) = dim else { return Err(Fault::Shape) };
            let size = usize::try_from(*n).ok().filter(|n| *n > 0).ok_or(Fault::Shape)?;
            shape.push(size);
        }
        Ok(shape)
    }

    fn to_i32(shape: &[usize]) -> Checked<Vec<i32>> {
        shape.iter().map(|&n| i32::try_from(n).map_err(|_| Fault::Shape)).collect()
    }

    fn product(shape: &[usize]) -> Checked<usize> {
        shape.iter().try_fold(1usize, |acc, &n| acc.checked_mul(n)).ok_or(Fault::Size)
    }

    fn from_f32(dims: &[V], input: &[V], device: &str) -> Checked<Self> {
        let device = Device::parse(device)?;
        let shape = Self::parse_shape(dims)?;
        let count = Self::product(&shape)?;
        if count != input.len() {
            return Err(Fault::Count);
        }
        let data = input.iter().map(|v| match v {
            V::Float(x) if (x.0 as f32).is_finite() => Ok(x.0 as f32),
            _ => Err(Fault::Nonfinite),
        }).collect::<Checked<Vec<_>>>()?;
        let shape = Self::to_i32(&shape)?;
        init_mlx();
        // SAFETY: MLX-C copies both slices. Their lengths match the validated shape and rank.
        let array = unsafe {
            mlx_array_new_data(data.as_ptr().cast(), shape.as_ptr(), shape.len() as i32, MLX_FLOAT32)
        };
        if array.ctx.is_null() {
            return Err(Fault::Create);
        }
        let array = copy_to_device(array, device)?;
        Ok(Self { array, owner: thread::current().id(), device, ready: false })
    }

    fn zeros(dims: &[V], dtype: &str, device: &str) -> Checked<Self> {
        let device = Device::parse(device)?;
        let dtype = dtype_from(dtype)?;
        if dtype != MLX_FLOAT32 && dtype != MLX_FLOAT16 && dtype != MLX_BFLOAT16 && dtype != MLX_UINT32 {
            return Err(Fault::Dtype);
        }
        let shape = Self::parse_shape(dims)?;
        let _count = Self::product(&shape)?;
        let shape = Self::to_i32(&shape)?;
        init_mlx();
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(device, |s| {
            // SAFETY: shape outlives the call and the output pointer is local.
            unsafe { mlx_zeros(&raw mut array, shape.as_ptr(), shape.len(), dtype, s) }
        })?;
        if code != 0 || array.ctx.is_null() {
            if !array.ctx.is_null() {
                // SAFETY: the failed call returned this owned wrapper and nothing else references it.
                unsafe { mlx_array_free(array); }
            }
            return Err(Fault::Op);
        }
        Ok(Self { array, owner: thread::current().id(), device, ready: false })
    }

    fn from_u32(dims: &[V], input: &[V], device: &str) -> Checked<Self> {
        let device = Device::parse(device)?;
        let shape = Self::parse_shape(dims)?;
        let count = Self::product(&shape)?;
        if count != input.len() {
            return Err(Fault::Count);
        }
        let data = input.iter().map(|v| match v {
            V::Int(n) if (0..=i64::from(u32::MAX)).contains(n) => Ok(*n as u32),
            _ => Err(Fault::Buffer),
        }).collect::<Checked<Vec<_>>>()?;
        let shape = Self::to_i32(&shape)?;
        init_mlx();
        // SAFETY: MLX-C copies both slices. Their lengths match the validated shape and rank.
        let array = unsafe {
            mlx_array_new_data(data.as_ptr().cast(), shape.as_ptr(), shape.len() as i32, MLX_UINT32)
        };
        if array.ctx.is_null() {
            return Err(Fault::Create);
        }
        let array = copy_to_device(array, device)?;
        Ok(Self { array, owner: thread::current().id(), device, ready: false })
    }

    fn from_le_bytes(dims: &[V], dtype: &str, data: &[u8], device: &str) -> Checked<Self> {
        let device = Device::parse(device)?;
        let dtype = dtype_from(dtype)?;
        let width = match dtype {
            MLX_UINT32 | MLX_FLOAT32 => 4,
            MLX_FLOAT16 | MLX_BFLOAT16 => 2,
            _ => return Err(Fault::Dtype),
        };
        let shape = Self::parse_shape(dims)?;
        let count = Self::product(&shape)?;
        if count.checked_mul(width) != Some(data.len()) {
            return Err(Fault::Count);
        }
        let shape = Self::to_i32(&shape)?;
        init_mlx();
        // MLX reads typed pointers; copy the bytes into an aligned element buffer first.
        let array = match dtype {
            MLX_UINT32 | MLX_FLOAT32 => {
                let mut words = Vec::with_capacity(count);
                for chunk in data.chunks_exact(4) {
                    words.push(u32::from_le_bytes([chunk[0], chunk[1], chunk[2], chunk[3]]));
                }
                // SAFETY: the aligned word buffer and shape outlive the copy MLX-C performs.
                unsafe { mlx_array_new_data(words.as_ptr().cast(), shape.as_ptr(), shape.len() as i32, dtype) }
            }
            MLX_FLOAT16 | MLX_BFLOAT16 => {
                let mut halfs = Vec::with_capacity(count);
                for chunk in data.chunks_exact(2) {
                    halfs.push(u16::from_le_bytes([chunk[0], chunk[1]]));
                }
                // SAFETY: the aligned half-word buffer and shape outlive the copy MLX-C performs.
                unsafe { mlx_array_new_data(halfs.as_ptr().cast(), shape.as_ptr(), shape.len() as i32, dtype) }
            }
            _ => return Err(Fault::Dtype),
        };
        if array.ctx.is_null() {
            return Err(Fault::Create);
        }
        let array = copy_to_device(array, device)?;
        Ok(Self { array, owner: thread::current().id(), device, ready: false })
    }

    fn check_pair(&self, rhs: &Self) -> Checked<()> {
        if self.device != rhs.device {
            return Err(Fault::Device);
        }
        if self.dtype() != rhs.dtype() {
            return Err(Fault::Dtype);
        }
        Ok(())
    }

    fn shape(&self) -> Vec<usize> {
        // SAFETY: the metadata pointer belongs to the live array and is copied immediately.
        unsafe {
            let rank = mlx_array_ndim(self.array);
            let ptr = mlx_array_shape(self.array);
            if ptr.is_null() { return Vec::new(); }
            std::slice::from_raw_parts(ptr, rank).iter().map(|&n| n.max(0) as usize).collect()
        }
    }

    fn dtype(&self) -> i32 {
        // SAFETY: the live array reports its dtype.
        unsafe { mlx_array_dtype(self.array) }
    }

    fn strides(&self, rank: usize) -> Checked<Vec<usize>> {
        if rank == 0 {
            return Ok(Vec::new());
        }
        // SAFETY: the stride pointer belongs to the live array and is copied immediately.
        unsafe {
            let ptr = mlx_array_strides(self.array);
            if ptr.is_null() {
                return Err(Fault::Read);
            }
            Ok(std::slice::from_raw_parts(ptr, rank).to_vec())
        }
    }

    fn adopt(&self, code: i32, array: Array) -> Checked<Self> {
        if code != 0 {
            if !array.ctx.is_null() {
                // SAFETY: the failed call returned this owned wrapper and nothing else references it.
                unsafe { mlx_array_free(array); }
            }
            return Err(Fault::Op);
        }
        if array.ctx.is_null() {
            return Err(Fault::Op);
        }
        Ok(Self { array, owner: self.owner, device: self.device, ready: false })
    }

    fn binary(&self, rhs: &Self, f: BinaryOp) -> Checked<Self> {
        self.check_pair(rhs)?;
        if self.shape() != rhs.shape() {
            return Err(Fault::Mismatch);
        }
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: both arrays are live borrows and the output pointer is local.
            unsafe { f(&raw mut array, self.array, rhs.array, s) }
        })?;
        self.adopt(code, array)
    }

    fn unary(&self, f: UnaryOp) -> Checked<Self> {
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the input is a live borrow and the output pointer is local.
            unsafe { f(&raw mut array, self.array, s) }
        })?;
        self.adopt(code, array)
    }

    fn scale(&self, factor: f32) -> Checked<Self> {
        if !factor.is_finite() {
            return Err(Fault::Nonfinite);
        }
        let dtype = self.dtype();
        if dtype != MLX_FLOAT32 && dtype != MLX_BFLOAT16 {
            return Err(Fault::Dtype);
        }
        init_mlx();
        let shape = [1i32];
        // SAFETY: the scalar buffer and shape outlive the copy MLX-C performs.
        let scalar = unsafe { mlx_array_new_data((&raw const factor).cast(), shape.as_ptr(), 1, MLX_FLOAT32) };
        if scalar.ctx.is_null() {
            return Err(Fault::Create);
        }
        let mut operand = scalar;
        if dtype == MLX_BFLOAT16 {
            let mut casted = Array { ctx: null_mut() };
            let cast = with_stream(self.device, |s| {
                // SAFETY: the scalar is live and the output pointer is local.
                unsafe { mlx_astype(&raw mut casted, scalar, MLX_BFLOAT16, s) }
            });
            // SAFETY: the FP32 scalar is not used after the cast.
            unsafe { mlx_array_free(scalar); }
            let code = match cast {
                Ok(code) => code,
                Err(_) => {
                    if !casted.ctx.is_null() {
                        // SAFETY: the failed cast returned this owned wrapper.
                        unsafe { mlx_array_free(casted); }
                    }
                    return Err(Fault::Op);
                }
            };
            if code != 0 || casted.ctx.is_null() {
                if !casted.ctx.is_null() {
                    // SAFETY: the failed cast returned this owned wrapper.
                    unsafe { mlx_array_free(casted); }
                }
                return Err(Fault::Op);
            }
            operand = casted;
        }
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: both operands are live; the scalar is freed after the graph retains its input.
            unsafe { mlx_multiply(&raw mut array, self.array, operand, s) }
        });
        // SAFETY: the operand is owned here and released once.
        unsafe { mlx_array_free(operand); }
        self.adopt(code?, array)
    }

    fn astype(&self, dtype: i32) -> Checked<Self> {
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the input is live and the output pointer is local.
            unsafe { mlx_astype(&raw mut array, self.array, dtype, s) }
        })?;
        self.adopt(code, array)
    }

    fn reshape(&self, dims: &[V]) -> Checked<Self> {
        let target = Self::parse_target(dims, &self.shape())?;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the shape slice is live for the call and the output pointer is local.
            unsafe { mlx_reshape(&raw mut array, self.array, target.as_ptr(), target.len(), s) }
        })?;
        self.adopt(code, array)
    }

    fn parse_target(dims: &[V], current: &[usize]) -> Checked<Vec<i32>> {
        if dims.is_empty() || dims.len() > 32 {
            return Err(Fault::Rank);
        }
        let size = Self::product(current)?;
        let mut target = Vec::with_capacity(dims.len());
        let mut inferred = None;
        let mut known = 1usize;
        for (i, dim) in dims.iter().enumerate() {
            let V::Int(n) = dim else { return Err(Fault::Shape) };
            if *n == -1 {
                if inferred.is_some() {
                    return Err(Fault::Shape);
                }
                inferred = Some(i);
                target.push(-1);
                continue;
            }
            let value = usize::try_from(*n).ok().filter(|n| *n > 0).ok_or(Fault::Shape)?;
            known = known.checked_mul(value).ok_or(Fault::Size)?;
            target.push(i32::try_from(value).map_err(|_| Fault::Shape)?);
        }
        match inferred {
            Some(i) => {
                if known == 0 || size % known != 0 {
                    return Err(Fault::Shape);
                }
                target[i] = i32::try_from(size / known).map_err(|_| Fault::Shape)?;
            }
            None => {
                if known != size {
                    return Err(Fault::Shape);
                }
            }
        }
        Ok(target)
    }

    fn transpose(&self, axes: &[V]) -> Checked<Self> {
        let shape = self.shape();
        if axes.len() != shape.len() {
            return Err(Fault::Axis);
        }
        let mut seen = vec![false; shape.len()];
        let mut list = Vec::with_capacity(axes.len());
        for axis in axes {
            let V::Int(n) = axis else { return Err(Fault::Axis) };
            let value = usize::try_from(*n).ok().filter(|&n| n < shape.len()).ok_or(Fault::Axis)?;
            if seen[value] {
                return Err(Fault::Axis);
            }
            seen[value] = true;
            list.push(value as i32);
        }
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the axis slice is live for the call and the output pointer is local.
            unsafe { mlx_transpose_axes(&raw mut array, self.array, list.as_ptr(), list.len(), s) }
        })?;
        self.adopt(code, array)
    }

    fn broadcast_to(&self, dims: &[V]) -> Checked<Self> {
        let current = self.shape();
        let target = Self::parse_shape(dims)?;
        if target.len() < current.len() {
            return Err(Fault::Shape);
        }
        let offset = target.len() - current.len();
        for (i, &dim) in current.iter().enumerate() {
            if dim != 1 && dim != target[offset + i] {
                return Err(Fault::Shape);
            }
        }
        let target = Self::to_i32(&target)?;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the shape slice is live for the call and the output pointer is local.
            unsafe { mlx_broadcast_to(&raw mut array, self.array, target.as_ptr(), target.len(), s) }
        })?;
        self.adopt(code, array)
    }

    fn normalized_axis(&self, axis: i64) -> Checked<usize> {
        let rank = self.shape().len() as i64;
        let normalized = if axis < 0 { axis + rank } else { axis };
        if normalized < 0 || normalized >= rank {
            return Err(Fault::Axis);
        }
        Ok(normalized as usize)
    }

    fn slice_axis(&self, axis: i64, start: i64, stop: i64) -> Checked<Self> {
        let shape = self.shape();
        let axis = self.normalized_axis(axis)?;
        let dim = shape[axis] as i64;
        if start < 0 || stop > dim || start > stop {
            return Err(Fault::Slice);
        }
        let mut starts = vec![0i32; shape.len()];
        let mut stops = Vec::with_capacity(shape.len());
        for &n in &shape {
            stops.push(i32::try_from(n).map_err(|_| Fault::Shape)?);
        }
        starts[axis] = start as i32;
        stops[axis] = stop as i32;
        let strides = vec![1i32; shape.len()];
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the three slices are live for the call and the output pointer is local.
            unsafe {
                mlx_slice(&raw mut array, self.array, starts.as_ptr(), starts.len(), stops.as_ptr(), stops.len(),
                          strides.as_ptr(), strides.len(), s)
            }
        })?;
        self.adopt(code, array)
    }

    fn slice_update_axis(&self, update: &Self, axis: i64, start: i64) -> Checked<Self> {
        self.check_pair(update)?;
        let shape = self.shape();
        let ushape = update.shape();
        if shape.len() != ushape.len() {
            return Err(Fault::Rank);
        }
        let axis = self.normalized_axis(axis)?;
        let dim = shape[axis] as i64;
        let extent = ushape[axis] as i64;
        if start < 0 || start + extent > dim {
            return Err(Fault::Slice);
        }
        for (i, (&a, &b)) in shape.iter().zip(ushape.iter()).enumerate() {
            if i != axis && a != b {
                return Err(Fault::Mismatch);
            }
        }
        let starts: Vec<i32> = (0..shape.len()).map(|i| if i == axis { start as i32 } else { 0 }).collect();
        let stops: Vec<i32> = (0..shape.len())
            .map(|i| if i == axis { (start + extent) as i32 } else { shape[i] as i32 })
            .collect();
        let strides = vec![1i32; shape.len()];
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the three slices are live for the call and the output pointer is local.
            unsafe {
                mlx_slice_update(&raw mut array, self.array, update.array, starts.as_ptr(), starts.len(),
                                 stops.as_ptr(), stops.len(), strides.as_ptr(), strides.len(), s)
            }
        })?;
        self.adopt(code, array)
    }

    /// In-place append into a preallocated buffer: replaces the capability's array with the
    /// slice_update result and frees the previous array handle right away, so MLX sees a uniquely
    /// owned buffer and updates it in place instead of copying the whole cache (16K, 13 layers:
    /// concat 15 ms per step, slice_update with the old handle alive 19.5 ms, this 2 ms).
    fn slice_update_inplace(&mut self, update: &Self, axis: i64, start: i64) -> Checked<()> {
        if self.owner != thread::current().id() {
            return Err(Fault::Thread);
        }
        if self.device != update.device || self.dtype() != update.dtype() {
            return Err(Fault::Device);
        }
        let shape = self.shape();
        let ushape = update.shape();
        if shape.len() != ushape.len() {
            return Err(Fault::Rank);
        }
        let axis = self.normalized_axis(axis)?;
        let dim = shape[axis] as i64;
        let extent = ushape[axis] as i64;
        if start < 0 || start + extent > dim {
            return Err(Fault::Slice);
        }
        for (i, (&a, &b)) in shape.iter().zip(ushape.iter()).enumerate() {
            if i != axis && a != b {
                return Err(Fault::Mismatch);
            }
        }
        let starts: Vec<i32> = (0..shape.len()).map(|i| if i == axis { start as i32 } else { 0 }).collect();
        let stops: Vec<i32> = (0..shape.len())
            .map(|i| if i == axis { (start + extent) as i32 } else { shape[i] as i32 })
            .collect();
        let strides = vec![1i32; shape.len()];
        let mut out = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the slices are live for the call, update is a live array, and the output pointer is local.
            unsafe {
                mlx_slice_update(&raw mut out, self.array, update.array, starts.as_ptr(), starts.len(),
                                 stops.as_ptr(), stops.len(), strides.as_ptr(), strides.len(), s)
            }
        })?;
        if code != 0 || out.ctx.is_null() {
            if !out.ctx.is_null() {
                // SAFETY: the failed call returned this owned wrapper.
                unsafe { mlx_array_free(out); }
            }
            return Err(Fault::Op);
        }
        // SAFETY: self.array is the previous owned wrapper; its graph inputs stay referenced by out.
        unsafe { mlx_array_free(self.array); }
        self.array = out;
        self.ready = false;
        Ok(())
    }

    fn concatenate(parts: &[&Self], axis: i64) -> Checked<Self> {
        let first = *parts.first().ok_or(Fault::List)?;
        let shape = first.shape();
        let axis = first.normalized_axis(axis)?;
        let mut arrays = Vec::with_capacity(parts.len());
        for part in parts {
            part.check_pair(first)?;
            let other = part.shape();
            if other.len() != shape.len() {
                return Err(Fault::Mismatch);
            }
            for (i, (&a, &b)) in shape.iter().zip(other.iter()).enumerate() {
                if i != axis && a != b {
                    return Err(Fault::Mismatch);
                }
            }
            arrays.push(part.array);
        }
        // SAFETY: the array values are live and copied by the vector constructor.
        let vector = unsafe { mlx_vector_array_new_data(arrays.as_ptr(), arrays.len()) };
        if vector.ctx.is_null() {
            return Err(Fault::Op);
        }
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(first.device, |s| {
            // SAFETY: the vector is live for the call and the output pointer is local.
            unsafe { mlx_concatenate_axis(&raw mut array, vector, axis as i32, s) }
        });
        // SAFETY: the vector is freed once after the call.
        unsafe { mlx_vector_array_free(vector); }
        first.adopt(code?, array)
    }

    fn repeat(&self, axis: i64, repeats: i64) -> Checked<Self> {
        if repeats <= 0 || repeats > i64::from(i32::MAX) {
            return Err(Fault::Axis);
        }
        let axis = self.normalized_axis(axis)? as i32;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the input is a live borrow and the output pointer is local.
            unsafe { mlx_repeat_axis(&raw mut array, self.array, repeats as i32, axis, s) }
        })?;
        self.adopt(code, array)
    }

    fn reduce(&self, kind: RuntimeOp, axis: i64) -> Checked<Self> {
        let axis = self.normalized_axis(axis)? as i32;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the input is a live borrow and the output pointer is local.
            unsafe {
                match kind {
                    RuntimeOp::TensorSum => mlx_sum_axis(&raw mut array, self.array, axis, false, s),
                    RuntimeOp::TensorMax => mlx_max_axis(&raw mut array, self.array, axis, false, s),
                    RuntimeOp::TensorArgmax => mlx_argmax_axis(&raw mut array, self.array, axis, false, s),
                    _ => return 1,
                }
            }
        })?;
        self.adopt(code, array)
    }

    fn dequantize(&self, scales: &Self, biases: &Self, bits: i64, group_size: i64, mode: &str) -> Checked<Self> {
        let scale_dtype = scales.dtype();
        if self.dtype() != MLX_UINT32 || (scale_dtype != MLX_FLOAT32 && scale_dtype != MLX_BFLOAT16)
            || biases.dtype() != scale_dtype {
            return Err(Fault::Dtype);
        }
        if self.device != scales.device || self.device != biases.device {
            return Err(Fault::Device);
        }
        let (bits, group_size) = quant_options(bits, group_size)?;
        if mode != "affine" {
            return Err(Fault::Mode);
        }
        let mode = CString::new(mode).map_err(|_| Fault::Mode)?;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: arrays are live borrows, optional values are local and mode is a live C string.
            unsafe {
                mlx_dequantize(&raw mut array, self.array, scales.array, biases.array, group_size, bits,
                               mode.as_ptr(), Array { ctx: null_mut() },
                               OptionalDtype { value: scale_dtype, has_value: true }, s)
            }
        })?;
        self.adopt(code, array)
    }

    fn quantized_matmul(&self, weight: &Self, scales: &Self, biases: &Self, transpose: bool, bits: i64, group_size: i64,
                        mode: &str) -> Checked<Self> {
        let act_dtype = self.dtype();
        if (act_dtype != MLX_FLOAT32 && act_dtype != MLX_BFLOAT16) || weight.dtype() != MLX_UINT32
            || scales.dtype() != act_dtype || biases.dtype() != act_dtype {
            return Err(Fault::Dtype);
        }
        if self.device != weight.device || self.device != scales.device || self.device != biases.device {
            return Err(Fault::Device);
        }
        let (bits, group_size) = quant_options(bits, group_size)?;
        if mode != "affine" {
            return Err(Fault::Mode);
        }
        let mode = CString::new(mode).map_err(|_| Fault::Mode)?;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: arrays are live borrows, optional values are local and mode is a live C string.
            unsafe {
                mlx_quantized_matmul(&raw mut array, self.array, weight.array, scales.array, biases.array,
                                     transpose, group_size, bits, mode.as_ptr(), s)
            }
        })?;
        self.adopt(code, array)
    }

    fn sdpa(&self, keys: &Self, values: &Self, scale: f32, mask: &Self) -> Checked<Self> {
        if !scale.is_finite() {
            return Err(Fault::Nonfinite);
        }
        let dtype = self.dtype();
        if dtype != MLX_FLOAT32 && dtype != MLX_BFLOAT16 {
            return Err(Fault::Dtype);
        }
        if keys.device != self.device || values.device != self.device || mask.device != self.device {
            return Err(Fault::Device);
        }
        if keys.dtype() != dtype || values.dtype() != dtype || mask.dtype() != dtype {
            return Err(Fault::Dtype);
        }
        let q = self.shape();
        let k = keys.shape();
        let v = values.shape();
        let m = mask.shape();
        if q.len() != 4 || k.len() != 4 || v.len() != 4 || m.len() < 2 || m.len() > 4 {
            return Err(Fault::Rank);
        }
        if q[0] != k[0] || q[0] != v[0] || k[1] != v[1] || k[2] != v[2] || k[3] != q[3] || k[1] == 0 || q[1] % k[1] != 0 {
            return Err(Fault::Shape);
        }
        let rows = m.len() - 2;
        if m[rows] != q[2] || m[rows + 1] != k[2] || m[..rows].iter().any(|&dim| dim != 1) {
            return Err(Fault::Shape);
        }
        let mode = CString::new("array").map_err(|_| Fault::Mode)?;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: queries, keys, values and mask are live borrows on this device; sinks is null and mode is live.
            unsafe {
                mlx_fast_scaled_dot_product_attention(&raw mut array, self.array, keys.array, values.array, scale, -1,
                    mode.as_ptr(), mask.array, Array { ctx: null_mut() }, false, s)
            }
        })?;
        self.adopt(code, array)
    }

    fn sdpa_windowed(&self, keys: &Self, values: &Self, scale: f32, window: i64) -> Checked<Self> {
        if !scale.is_finite() {
            return Err(Fault::Nonfinite);
        }
        let dtype = self.dtype();
        if dtype != MLX_FLOAT32 && dtype != MLX_BFLOAT16 {
            return Err(Fault::Dtype);
        }
        if keys.device != self.device || values.device != self.device {
            return Err(Fault::Device);
        }
        if keys.dtype() != dtype || values.dtype() != dtype {
            return Err(Fault::Dtype);
        }
        let window = i32::try_from(window).map_err(|_| Fault::Shape)?;
        if window == 0 || window < -1 {
            return Err(Fault::Shape);
        }
        let q = self.shape();
        let k = keys.shape();
        let v = values.shape();
        if q.len() != 4 || k.len() != 4 || v.len() != 4 {
            return Err(Fault::Rank);
        }
        if q[0] != k[0] || q[0] != v[0] || k[1] != v[1] || k[2] != v[2] || k[3] != q[3] || k[1] == 0 || q[1] % k[1] != 0 {
            return Err(Fault::Shape);
        }
        if q[2] == 0 || k[2] < q[2] {
            return Err(Fault::Shape);
        }
        let mode = CString::new("causal").map_err(|_| Fault::Mode)?;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: queries, keys and values are live borrows on this device; mask and sinks are null and mode is live.
            unsafe {
                mlx_fast_scaled_dot_product_attention(&raw mut array, self.array, keys.array, values.array, scale, window,
                    mode.as_ptr(), Array { ctx: null_mut() }, Array { ctx: null_mut() }, false, s)
            }
        })?;
        self.adopt(code, array)
    }

    fn centered_rms_norm(&self, weight: &Self, ones: &Self, eps: f32) -> Checked<Self> {
        let dtype = self.dtype();
        let wdtype = weight.dtype();
        if dtype != MLX_FLOAT32 && dtype != MLX_BFLOAT16 {
            return Err(Fault::Dtype);
        }
        if (wdtype != MLX_FLOAT32 && wdtype != MLX_BFLOAT16) || ones.dtype() != MLX_FLOAT32 {
            return Err(Fault::Dtype);
        }
        if !eps.is_finite() || eps <= 0.0 {
            return Err(Fault::Shape);
        }
        if self.device != weight.device || self.device != ones.device {
            return Err(Fault::Device);
        }
        let shape = self.shape();
        let last = *shape.last().ok_or(Fault::Rank)?;
        if weight.shape() != [last] || ones.shape() != [last] {
            return Err(Fault::Mismatch);
        }
        let scalar_shape = [1i32];
        // SAFETY: the scalar and shape outlive the copy MLX-C performs.
        let eps_array = unsafe { mlx_array_new_data((&raw const eps).cast(), scalar_shape.as_ptr(), 1, MLX_FLOAT32) };
        if eps_array.ctx.is_null() {
            return Err(Fault::Create);
        }
        let inputs = [self.array, weight.array, ones.array, eps_array];
        // SAFETY: the vector copies the four live array handles; it is freed after the call.
        let vector = unsafe { mlx_vector_array_new_data(inputs.as_ptr(), inputs.len()) };
        let mut outputs = VectorArray { ctx: null_mut() };
        if self.device == Device::Cpu {
            let direct = unsafe { centered_rms_norm_arrays(&inputs, self.device) };
            // SAFETY: the vector and the scalar are freed once after the call.
            unsafe {
                mlx_vector_array_free(vector);
                mlx_array_free(eps_array);
            }
            return self.adopt(0, direct?);
        }
        let closure = compiled_centered(self.device);
        let code = match closure {
            Ok(closure) => unsafe { mlx_closure_apply(&raw mut outputs, closure, vector) },
            Err(_) => 1,
        };
        // SAFETY: both vectors and the scalar are freed once after the call.
        unsafe {
            mlx_vector_array_free(vector);
            mlx_array_free(eps_array);
        }
        if code != 0 {
            if !outputs.ctx.is_null() {
                unsafe { mlx_vector_array_free(outputs); }
            }
            return Err(Fault::Op);
        }
        let mut array = Array { ctx: null_mut() };
        let got = unsafe { mlx_vector_array_get(&raw mut array, outputs, 0) };
        unsafe { mlx_vector_array_free(outputs); }
        if got != 0 {
            return Err(Fault::Op);
        }
        self.adopt(0, array)
    }

    fn rms_norm_compiled(&self, eps: f32) -> Checked<Self> {
        let dtype = self.dtype();
        if dtype != MLX_FLOAT32 && dtype != MLX_BFLOAT16 {
            return Err(Fault::Dtype);
        }
        if !eps.is_finite() || eps <= 0.0 {
            return Err(Fault::Shape);
        }
        let shape = self.shape();
        let last = *shape.last().ok_or(Fault::Rank)?;
        if last == 0 {
            return Err(Fault::Shape);
        }
        let scalar_shape = [1i32];
        // SAFETY: the scalar outlives the copy MLX-C performs.
        let eps_array = unsafe { mlx_array_new_data((&raw const eps).cast(), scalar_shape.as_ptr(), 1, MLX_FLOAT32) };
        if eps_array.ctx.is_null() {
            return Err(Fault::Create);
        }
        let inputs = [self.array, eps_array];
        // SAFETY: the vector copies the two live array handles; it is freed after the call.
        let vector = unsafe { mlx_vector_array_new_data(inputs.as_ptr(), inputs.len()) };
        let mut outputs = VectorArray { ctx: null_mut() };
        if self.device == Device::Cpu {
            let direct = unsafe { rms_norm_compiled_arrays(&inputs, self.device) };
            // SAFETY: the vector and the scalar are freed once after the call.
            unsafe {
                mlx_vector_array_free(vector);
                mlx_array_free(eps_array);
            }
            return self.adopt(0, direct?);
        }
        let closure = compiled_rms(self.device);
        let code = match closure {
            Ok(closure) => unsafe { mlx_closure_apply(&raw mut outputs, closure, vector) },
            Err(_) => 1,
        };
        // SAFETY: both vectors and the scalar are freed once after the call.
        unsafe {
            mlx_vector_array_free(vector);
            mlx_array_free(eps_array);
        }
        if code != 0 {
            if !outputs.ctx.is_null() {
                unsafe { mlx_vector_array_free(outputs); }
            }
            return Err(Fault::Op);
        }
        let mut array = Array { ctx: null_mut() };
        let got = unsafe { mlx_vector_array_get(&raw mut array, outputs, 0) };
        unsafe { mlx_vector_array_free(outputs); }
        if got != 0 {
            return Err(Fault::Op);
        }
        self.adopt(0, array)
    }

    /// Shared validation for the centered-norm weight/ones/eps triple against this tensor's last
    /// dimension; returns the last dimension.
    fn norm_operands(&self, weight: &Self, ones: &Self, eps: f32) -> Checked<usize> {
        let dtype = self.dtype();
        let wdtype = weight.dtype();
        if dtype != MLX_FLOAT32 && dtype != MLX_BFLOAT16 {
            return Err(Fault::Dtype);
        }
        if (wdtype != MLX_FLOAT32 && wdtype != MLX_BFLOAT16) || ones.dtype() != MLX_FLOAT32 {
            return Err(Fault::Dtype);
        }
        if !eps.is_finite() || eps <= 0.0 {
            return Err(Fault::Shape);
        }
        if self.device != weight.device || self.device != ones.device {
            return Err(Fault::Device);
        }
        let shape = self.shape();
        let last = *shape.last().ok_or(Fault::Rank)?;
        if weight.shape() != [last] || ones.shape() != [last] {
            return Err(Fault::Mismatch);
        }
        Ok(last)
    }

    /// Fused RMSNorm through MLX's fast kernel: `x * rsqrt(mean(x^2) + eps)` with an optional
    /// weight multiplied inside the same kernel (no weight for q/k/embedding norms, the final
    /// norm's weight otherwise). Weight, when present, must match x's dtype.
    fn fast_rms_norm(&self, weight: Option<&Self>, eps: f32) -> Checked<Self> {
        let dtype = self.dtype();
        if !eps.is_finite() || eps <= 0.0 {
            return Err(Fault::Shape);
        }
        let shape = self.shape();
        let last = *shape.last().ok_or(Fault::Rank)?;
        if last == 0 {
            return Err(Fault::Shape);
        }
        let weight_array = match weight {
            Some(w) => {
                if w.device != self.device {
                    return Err(Fault::Device);
                }
                if w.dtype() != dtype {
                    return Err(Fault::Dtype);
                }
                if w.shape() != [last] {
                    return Err(Fault::Mismatch);
                }
                w.array
            }
            None => Array { ctx: null_mut() },
        };
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the input and optional weight are live borrows on this device.
            unsafe { mlx_fast_rms_norm(&raw mut array, self.array, weight_array, eps, s) }
        })?;
        self.adopt(code, array)
    }

    /// The donor's compiled `_prepare_mlp_input`: returns
    /// `(residual + centered_rms_norm(attn, post_w, post_eps), centered_rms_norm(hidden, pre_w,
    /// pre_eps))` in one compiled call.
    fn prepare_mlp_input(&self, attn: &Self, post_w: &Self, pre_w: &Self, ones: &Self,
                         post_eps: f32, pre_eps: f32) -> Checked<(Self, Self)> {
        self.norm_operands(pre_w, ones, pre_eps)?;
        attn.norm_operands(post_w, ones, post_eps)?;
        if self.device != attn.device {
            return Err(Fault::Device);
        }
        if self.dtype() != attn.dtype() || self.shape() != attn.shape() {
            return Err(Fault::Mismatch);
        }
        let scalar_shape = [1i32];
        // SAFETY: the scalars and shape outlive the copies MLX-C performs.
        let post_array = unsafe { mlx_array_new_data((&raw const post_eps).cast(), scalar_shape.as_ptr(), 1, MLX_FLOAT32) };
        if post_array.ctx.is_null() {
            return Err(Fault::Create);
        }
        let pre_array = unsafe { mlx_array_new_data((&raw const pre_eps).cast(), scalar_shape.as_ptr(), 1, MLX_FLOAT32) };
        if pre_array.ctx.is_null() {
            // SAFETY: the first scalar is freed once on this failure path.
            unsafe { mlx_array_free(post_array); }
            return Err(Fault::Create);
        }
        let inputs = [self.array, attn.array, post_w.array, pre_w.array, ones.array, post_array, pre_array];
        if self.device == Device::Cpu {
            let direct = unsafe { prepare_mlp_arrays(&inputs, self.device) };
            // SAFETY: both scalars are freed once after the direct call.
            unsafe {
                mlx_array_free(post_array);
                mlx_array_free(pre_array);
            }
            let (hidden, mlp_in) = direct?;
            return Ok((Self { array: hidden, owner: self.owner, device: self.device, ready: false },
                Self { array: mlp_in, owner: self.owner, device: self.device, ready: false }));
        }
        // SAFETY: the vector copies the seven live array handles; it is freed after the call.
        let vector = unsafe { mlx_vector_array_new_data(inputs.as_ptr(), inputs.len()) };
        let mut outputs = VectorArray { ctx: null_mut() };
        let code = match compiled_prepare(self.device) {
            Ok(closure) => unsafe { mlx_closure_apply(&raw mut outputs, closure, vector) },
            Err(_) => 1,
        };
        // SAFETY: the vector and both scalars are freed once after the call.
        unsafe {
            mlx_vector_array_free(vector);
            mlx_array_free(post_array);
            mlx_array_free(pre_array);
        }
        if code != 0 || outputs.ctx.is_null() {
            if !outputs.ctx.is_null() {
                // SAFETY: the failed call returned this owned wrapper.
                unsafe { mlx_vector_array_free(outputs); }
            }
            return Err(Fault::Op);
        }
        let mut hidden = Array { ctx: null_mut() };
        let mut mlp_in = Array { ctx: null_mut() };
        let got0 = unsafe { mlx_vector_array_get(&raw mut hidden, outputs, 0) };
        let got1 = unsafe { mlx_vector_array_get(&raw mut mlp_in, outputs, 1) };
        // SAFETY: both output arrays were extracted above and the vector is freed once.
        unsafe { mlx_vector_array_free(outputs); }
        if got0 != 0 || got1 != 0 || hidden.ctx.is_null() || mlp_in.ctx.is_null() {
            // SAFETY: each extracted handle is owned here and freed once on this failure path.
            unsafe {
                if !hidden.ctx.is_null() { mlx_array_free(hidden); }
                if !mlp_in.ctx.is_null() { mlx_array_free(mlp_in); }
            }
            return Err(Fault::Op);
        }
        Ok((Self { array: hidden, owner: self.owner, device: self.device, ready: false },
            Self { array: mlp_in, owner: self.owner, device: self.device, ready: false }))
    }

    /// The donor's compiled `_finish_mlp`: `residual + centered_rms_norm(mlp_out, post_w, eps)` in
    /// one compiled call.
    fn finish_mlp(&self, mlp_out: &Self, post_w: &Self, ones: &Self, eps: f32) -> Checked<Self> {
        self.norm_operands(post_w, ones, eps)?;
        if self.device != mlp_out.device {
            return Err(Fault::Device);
        }
        if self.dtype() != mlp_out.dtype() || self.shape() != mlp_out.shape() {
            return Err(Fault::Mismatch);
        }
        let scalar_shape = [1i32];
        // SAFETY: the scalar and shape outlive the copy MLX-C performs.
        let eps_array = unsafe { mlx_array_new_data((&raw const eps).cast(), scalar_shape.as_ptr(), 1, MLX_FLOAT32) };
        if eps_array.ctx.is_null() {
            return Err(Fault::Create);
        }
        let inputs = [self.array, mlp_out.array, post_w.array, ones.array, eps_array];
        // SAFETY: the vector copies the five live array handles; it is freed after the call.
        let vector = unsafe { mlx_vector_array_new_data(inputs.as_ptr(), inputs.len()) };
        let mut outputs = VectorArray { ctx: null_mut() };
        if self.device == Device::Cpu {
            let direct = unsafe { finish_mlp_arrays(&inputs, self.device) };
            // SAFETY: the vector and the scalar are freed once after the call.
            unsafe {
                mlx_vector_array_free(vector);
                mlx_array_free(eps_array);
            }
            return self.adopt(0, direct?);
        }
        let closure = compiled_finish(self.device);
        let code = match closure {
            Ok(closure) => unsafe { mlx_closure_apply(&raw mut outputs, closure, vector) },
            Err(_) => 1,
        };
        // SAFETY: the vector and the scalar are freed once after the call.
        unsafe {
            mlx_vector_array_free(vector);
            mlx_array_free(eps_array);
        }
        if code != 0 || outputs.ctx.is_null() {
            if !outputs.ctx.is_null() {
                // SAFETY: the failed call returned this owned wrapper.
                unsafe { mlx_vector_array_free(outputs); }
            }
            return Err(Fault::Op);
        }
        let mut array = Array { ctx: null_mut() };
        let got = unsafe { mlx_vector_array_get(&raw mut array, outputs, 0) };
        // SAFETY: the output array was extracted above and the vector is freed once.
        unsafe { mlx_vector_array_free(outputs); }
        if got != 0 || array.ctx.is_null() {
            if !array.ctx.is_null() {
                // SAFETY: the extracted handle is owned here and freed once.
                unsafe { mlx_array_free(array); }
            }
            return Err(Fault::Op);
        }
        self.adopt(0, array)
    }

    fn rope(&self, dims: i64, theta: f32, offset: i64) -> Checked<Self> {
        let dtype = self.dtype();
        if dtype != MLX_FLOAT32 && dtype != MLX_BFLOAT16 {
            return Err(Fault::Dtype);
        }
        if !theta.is_finite() || theta <= 0.0 {
            return Err(Fault::Nonfinite);
        }
        let dims = i32::try_from(dims).map_err(|_| Fault::Shape)?;
        let offset = i32::try_from(offset).map_err(|_| Fault::Shape)?;
        let shape = self.shape();
        if shape.len() < 3 || dims <= 0 || dims % 2 != 0 || i64::from(dims) > shape[shape.len() - 1] as i64 || offset < 0 {
            return Err(Fault::Shape);
        }
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: the input is a live borrow and freqs is null.
            unsafe {
                mlx_fast_rope(&raw mut array, self.array, dims, false, OptionalFloat { value: theta, has_value: true },
                    1.0, offset, Array { ctx: null_mut() }, s)
            }
        })?;
        self.adopt(code, array)
    }

    fn eval(&mut self) -> Checked<()> {
        // SAFETY: the evaluator holds the only mutable borrow and the array is live.
        let code = with_stream(self.device, |s| unsafe {
            let evaluated = mlx_array_eval(self.array);
            if evaluated != 0 {
                return evaluated;
            }
            mlx_synchronize(s)
        })?;
        if code != 0 {
            return Err(Fault::Eval);
        }
        self.ready = true;
        Ok(())
    }

    /// Schedule evaluation of these tensors on their device without waiting. Unlike `eval` it
    /// does not synchronize the stream, so later queued work can overlap; `wait` blocks on one
    /// output's own completion only. The outputs are scheduled together, as MLX's async_eval.
    fn async_eval(tensors: &[&Self]) -> Checked<()> {
        let Some(first) = tensors.first() else { return Err(Fault::List) };
        for tensor in tensors {
            if tensor.device != first.device {
                return Err(Fault::Device);
            }
        }
        init_mlx();
        let inputs: Vec<Array> = tensors.iter().map(|tensor| tensor.array).collect();
        // SAFETY: the vector copies the live array handles and is freed once after the call.
        let vector = unsafe { mlx_vector_array_new_data(inputs.as_ptr(), inputs.len()) };
        if vector.ctx.is_null() {
            return Err(Fault::Op);
        }
        // SAFETY: async_eval schedules the graphs and keeps its own references to the outputs.
        let code = unsafe { mlx_async_eval(vector) };
        // SAFETY: the vector is freed once after the call.
        unsafe { mlx_vector_array_free(vector); }
        if code != 0 {
            return Err(Fault::Eval);
        }
        Ok(())
    }

    /// Wait for this tensor's own evaluation to complete without synchronizing unrelated queued
    /// stream work (an `async_eval` issued later stays in flight).
    fn wait(&mut self) -> Checked<()> {
        init_mlx();
        // SAFETY: the evaluator holds the only mutable borrow and the array is live.
        let code = unsafe { mlx_array_eval(self.array) };
        if code != 0 {
            return Err(Fault::Eval);
        }
        self.ready = true;
        Ok(())
    }

    /// Gather rows of `self` along `axis` using an integer device index tensor.
    fn take_axis(&self, indices: &Self, axis: i64) -> Checked<Self> {
        if self.device != indices.device {
            return Err(Fault::Device);
        }
        let index_dtype = indices.dtype();
        if index_dtype != MLX_UINT32 && index_dtype != MLX_INT32 {
            return Err(Fault::Dtype);
        }
        let axis = i32::try_from(self.normalized_axis(axis)?).map_err(|_| Fault::Axis)?;
        let mut array = Array { ctx: null_mut() };
        let code = with_stream(self.device, |s| {
            // SAFETY: both arrays are live borrows on this device and the output pointer is local.
            unsafe { mlx_take_axis(&raw mut array, self.array, indices.array, axis, s) }
        })?;
        self.adopt(code, array)
    }

    fn read_f32(&self) -> Checked<V> {
        if !self.ready {
            return Err(Fault::Pending);
        }
        if self.dtype() != MLX_FLOAT32 {
            return Err(Fault::Dtype);
        }
        let shape = self.shape();
        let count = Self::product(&shape)?;
        let strides = self.strides(shape.len())?;
        // SAFETY: the array is evaluated FP32 storage on its device; offsets use the live strides.
        let values = unsafe {
            if mlx_array_size(self.array) != count {
                return Err(Fault::Read);
            }
            let ptr = mlx_array_data_float32(self.array);
            if ptr.is_null() || !ptr.is_aligned() {
                return Err(Fault::Read);
            }
            gather(ptr, &shape, &strides)?
        };
        if !values.iter().all(|v| v.is_finite()) {
            return Err(Fault::Nonfinite);
        }
        Ok(V::List(values.iter().map(|&x| V::Float(FloatValue::new(f64::from(x)))).collect()))
    }

    fn read_u32(&self) -> Checked<V> {
        if !self.ready {
            return Err(Fault::Pending);
        }
        if self.dtype() != MLX_UINT32 {
            return Err(Fault::Dtype);
        }
        let shape = self.shape();
        let count = Self::product(&shape)?;
        let strides = self.strides(shape.len())?;
        // SAFETY: the array is evaluated uint32 storage on its device; offsets use the live strides.
        let values = unsafe {
            if mlx_array_size(self.array) != count {
                return Err(Fault::Read);
            }
            let ptr = mlx_array_data_uint32(self.array);
            if ptr.is_null() || !ptr.is_aligned() {
                return Err(Fault::Read);
            }
            gather(ptr, &shape, &strides)?
        };
        Ok(V::List(values.iter().map(|&x| V::Int(i64::from(x))).collect()))
    }

    fn to_le_bytes(&self) -> Checked<Vec<u8>> {
        if !self.ready {
            return Err(Fault::Pending);
        }
        let dtype = self.dtype();
        if dtype != MLX_FLOAT32 && dtype != MLX_UINT32 && dtype != MLX_BFLOAT16 {
            return Err(Fault::Dtype);
        }
        let shape = self.shape();
        let count = Self::product(&shape)?;
        let strides = self.strides(shape.len())?;
        // SAFETY: the array is evaluated storage on its device; offsets use the live strides.
        let bytes = unsafe {
            if mlx_array_size(self.array) != count {
                return Err(Fault::Read);
            }
            match dtype {
                MLX_FLOAT32 => {
                    let ptr = mlx_array_data_float32(self.array);
                    if ptr.is_null() || !ptr.is_aligned() {
                        return Err(Fault::Read);
                    }
                    let words = gather(ptr.cast::<u32>(), &shape, &strides)?;
                    let mut out = Vec::with_capacity(words.len() * 4);
                    for word in words {
                        out.extend_from_slice(&word.to_le_bytes());
                    }
                    out
                }
                MLX_UINT32 => {
                    let ptr = mlx_array_data_uint32(self.array);
                    if ptr.is_null() || !ptr.is_aligned() {
                        return Err(Fault::Read);
                    }
                    let words = gather(ptr, &shape, &strides)?;
                    let mut out = Vec::with_capacity(words.len() * 4);
                    for word in words {
                        out.extend_from_slice(&word.to_le_bytes());
                    }
                    out
                }
                MLX_BFLOAT16 => {
                    let ptr = mlx_array_data_bfloat16(self.array);
                    if ptr.is_null() || !ptr.is_aligned() {
                        return Err(Fault::Read);
                    }
                    let halfs = gather(ptr, &shape, &strides)?;
                    let mut out = Vec::with_capacity(halfs.len() * 2);
                    for half in halfs {
                        out.extend_from_slice(&half.to_le_bytes());
                    }
                    out
                }
                _ => return Err(Fault::Dtype),
            }
        };
        Ok(bytes)
    }
}

enum Json {
    Null, Int(i64), Float, Str(String), Arr(Vec<Json>), Obj(Vec<(String, Json)>),
}

struct JsonParser<'a> {
    bytes: &'a [u8],
    pos: usize,
    depth: usize,
}

impl<'a> JsonParser<'a> {
    fn new(bytes: &'a [u8]) -> Self {
        Self { bytes, pos: 0, depth: 0 }
    }

    fn skip_ws(&mut self) {
        while self.pos < self.bytes.len() && matches!(self.bytes[self.pos], b' ' | b'\n' | b'\r' | b'\t') {
            self.pos += 1;
        }
    }

    fn peek(&self) -> Option<u8> {
        self.bytes.get(self.pos).copied()
    }

    fn expect(&mut self, byte: u8) -> Checked<()> {
        self.skip_ws();
        if self.peek() == Some(byte) {
            self.pos += 1;
            Ok(())
        } else {
            Err(Fault::Op)
        }
    }

    fn parse_value(&mut self) -> Checked<Json> {
        self.skip_ws();
        if self.depth > 32 {
            return Err(Fault::Op);
        }
        match self.peek().ok_or(Fault::Op)? {
            b'{' => self.parse_obj(),
            b'[' => self.parse_arr(),
            b'"' => Ok(Json::Str(self.parse_str()?)),
            b't' => { self.literal(b"true")?; Ok(Json::Null) }
            b'f' => { self.literal(b"false")?; Ok(Json::Null) }
            b'n' => { self.literal(b"null")?; Ok(Json::Null) }
            b'-' | b'0'..=b'9' => self.parse_number(),
            _ => Err(Fault::Op),
        }
    }

    fn literal(&mut self, word: &[u8]) -> Checked<()> {
        if self.bytes.get(self.pos..self.pos + word.len()) == Some(word) {
            self.pos += word.len();
            Ok(())
        } else {
            Err(Fault::Op)
        }
    }

    fn parse_number(&mut self) -> Checked<Json> {
        let start = self.pos;
        let mut negative = false;
        if self.peek() == Some(b'-') {
            negative = true;
            self.pos += 1;
        }
        let digits = self.pos;
        while matches!(self.peek(), Some(b'0'..=b'9')) {
            self.pos += 1;
        }
        if self.pos == digits {
            return Err(Fault::Op);
        }
        let mut float = false;
        if matches!(self.peek(), Some(b'.' | b'e' | b'E')) {
            float = true;
            while matches!(self.peek(), Some(b'0'..=b'9' | b'.' | b'e' | b'E' | b'+' | b'-')) {
                self.pos += 1;
            }
        }
        if float {
            return Ok(Json::Float);
        }
        let text = std::str::from_utf8(&self.bytes[start..self.pos]).map_err(|_| Fault::Op)?;
        let value: i64 = text.parse().map_err(|_| Fault::Op)?;
        if negative && value == 0 {
            return Err(Fault::Op);
        }
        Ok(Json::Int(value))
    }

    fn parse_str(&mut self) -> Checked<String> {
        self.expect(b'"')?;
        let mut out: Vec<u8> = Vec::new();
        loop {
            let byte = *self.bytes.get(self.pos).ok_or(Fault::Op)?;
            self.pos += 1;
            match byte {
                b'"' => break,
                b'\\' => {
                    let escape = *self.bytes.get(self.pos).ok_or(Fault::Op)?;
                    self.pos += 1;
                    match escape {
                        b'"' => out.push(b'"'),
                        b'\\' => out.push(b'\\'),
                        b'/' => out.push(b'/'),
                        b'b' => out.push(8),
                        b'f' => out.push(12),
                        b'n' => out.push(b'\n'),
                        b'r' => out.push(b'\r'),
                        b't' => out.push(b'\t'),
                        b'u' => {
                            let mut code = self.hex4()?;
                            if (0xD800..=0xDBFF).contains(&code) {
                                if self.bytes.get(self.pos) != Some(&b'\\') || self.bytes.get(self.pos + 1) != Some(&b'u') {
                                    return Err(Fault::Op);
                                }
                                self.pos += 2;
                                let low = self.hex4()?;
                                if !(0xDC00..=0xDFFF).contains(&low) {
                                    return Err(Fault::Op);
                                }
                                code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00);
                            } else if (0xDC00..=0xDFFF).contains(&code) {
                                return Err(Fault::Op);
                            }
                            let ch = char::from_u32(code).ok_or(Fault::Op)?;
                            let mut buffer = [0u8; 4];
                            out.extend_from_slice(ch.encode_utf8(&mut buffer).as_bytes());
                        }
                        _ => return Err(Fault::Op),
                    }
                }
                0x00..=0x1F => return Err(Fault::Op),
                other => out.push(other),
            }
        }
        String::from_utf8(out).map_err(|_| Fault::Op)
    }

    fn hex4(&mut self) -> Checked<u32> {
        let mut value = 0u32;
        for _ in 0..4 {
            let byte = *self.bytes.get(self.pos).ok_or(Fault::Op)?;
            self.pos += 1;
            let digit = match byte {
                b'0'..=b'9' => u32::from(byte - b'0'),
                b'a'..=b'f' => u32::from(byte - b'a') + 10,
                b'A'..=b'F' => u32::from(byte - b'A') + 10,
                _ => return Err(Fault::Op),
            };
            value = (value << 4) | digit;
        }
        Ok(value)
    }

    fn parse_arr(&mut self) -> Checked<Json> {
        self.expect(b'[')?;
        self.depth += 1;
        let mut items = Vec::new();
        self.skip_ws();
        if self.peek() == Some(b']') {
            self.pos += 1;
            self.depth -= 1;
            return Ok(Json::Arr(items));
        }
        loop {
            items.push(self.parse_value()?);
            self.skip_ws();
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b']') => { self.pos += 1; break; }
                _ => return Err(Fault::Op),
            }
        }
        self.depth -= 1;
        Ok(Json::Arr(items))
    }

    fn parse_obj(&mut self) -> Checked<Json> {
        self.expect(b'{')?;
        self.depth += 1;
        let mut entries: Vec<(String, Json)> = Vec::new();
        let mut seen: BTreeSet<String> = BTreeSet::new();
        self.skip_ws();
        if self.peek() == Some(b'}') {
            self.pos += 1;
            self.depth -= 1;
            return Ok(Json::Obj(entries));
        }
        loop {
            self.skip_ws();
            let key = self.parse_str()?;
            if !seen.insert(key.clone()) {
                return Err(Fault::Op);
            }
            self.expect(b':')?;
            let value = self.parse_value()?;
            entries.push((key, value));
            self.skip_ws();
            match self.peek() {
                Some(b',') => self.pos += 1,
                Some(b'}') => { self.pos += 1; break; }
                _ => return Err(Fault::Op),
            }
        }
        self.depth -= 1;
        Ok(Json::Obj(entries))
    }
}

fn json_ints(value: &Json) -> Checked<Vec<i64>> {
    let Json::Arr(items) = value else { return Err(Fault::Op) };
    let mut out = Vec::with_capacity(items.len());
    for item in items {
        let Json::Int(value) = item else { return Err(Fault::Op) };
        out.push(*value);
    }
    Ok(out)
}

fn safetensors_dtype_width(dtype: &str) -> Checked<usize> {
    match dtype {
        "BOOL" | "U8" | "I8" | "F8_E5M2" | "F8_E4M3" => Ok(1),
        "U16" | "I16" | "F16" | "BF16" => Ok(2),
        "U32" | "I32" | "F32" => Ok(4),
        "U64" | "I64" | "F64" => Ok(8),
        _ => Err(Fault::Op),
    }
}

fn validate_safetensors(header: &[u8], data_len: u64) -> Checked<()> {
    let mut parser = JsonParser::new(header);
    let root = parser.parse_value()?;
    parser.skip_ws();
    if parser.pos != header.len() {
        return Err(Fault::Op);
    }
    let Json::Obj(entries) = root else { return Err(Fault::Op) };
    let mut ranges: Vec<(u64, u64)> = Vec::new();
    for (name, value) in entries {
        if name == "__metadata__" {
            let Json::Obj(fields) = value else { return Err(Fault::Op) };
            if fields.iter().any(|(_, item)| !matches!(item, Json::Str(_))) {
                return Err(Fault::Op);
            }
            continue;
        }
        let Json::Obj(fields) = value else { return Err(Fault::Op) };
        let mut dtype = None;
        let mut shape = None;
        let mut offsets = None;
        for (key, item) in fields {
            match key.as_str() {
                "dtype" => {
                    let Json::Str(text) = item else { return Err(Fault::Op) };
                    dtype = Some(text);
                }
                "shape" => shape = Some(json_ints(&item)?),
                "data_offsets" => offsets = Some(json_ints(&item)?),
                _ => {}
            }
        }
        let width = safetensors_dtype_width(dtype.as_deref().ok_or(Fault::Op)?)?;
        let shape = shape.ok_or(Fault::Op)?;
        let mut count: u64 = 1;
        for dim in shape {
            if dim < 0 {
                return Err(Fault::Op);
            }
            count = count.checked_mul(dim as u64).ok_or(Fault::Op)?;
        }
        let expected = count.checked_mul(width as u64).ok_or(Fault::Op)?;
        let offsets = offsets.ok_or(Fault::Op)?;
        if offsets.len() != 2 {
            return Err(Fault::Op);
        }
        if offsets[0] < 0 || offsets[1] < offsets[0] {
            return Err(Fault::Op);
        }
        let begin = offsets[0] as u64;
        let end = offsets[1] as u64;
        if end > data_len || end - begin != expected {
            return Err(Fault::Op);
        }
        ranges.push((begin, end));
    }
    ranges.sort_by_key(|&(begin, end)| (begin, end));
    let mut covered: u64 = 0;
    for (begin, end) in ranges {
        if begin == end {
            continue;
        }
        if begin < covered {
            return Err(Fault::Op);
        }
        if begin != covered {
            return Err(Fault::Op);
        }
        covered = end;
    }
    if covered != data_len {
        return Err(Fault::Op);
    }
    Ok(())
}

fn validate_safetensors_file(file: &std::fs::File) -> Checked<()> {
    let total = file.metadata().map_err(|_| Fault::Op)?.len();
    if total < 8 {
        return Err(Fault::Op);
    }
    let mut prefix = [0u8; 8];
    (&*file).read_exact(&mut prefix).map_err(|_| Fault::Op)?;
    let header_len = u64::from_le_bytes(prefix);
    if header_len == 0 {
        return Err(Fault::Op);
    }
    let data_start = 8u64.checked_add(header_len).ok_or(Fault::Op)?;
    if data_start > total {
        return Err(Fault::Op);
    }
    if header_len > 64 * 1024 * 1024 {
        return Err(Fault::Op);
    }
    let mut header = vec![0u8; header_len as usize];
    (&*file).read_exact(&mut header).map_err(|_| Fault::Op)?;
    validate_safetensors(&header, total - data_start)
}

fn copy_to_device(array: Array, device: Device) -> Checked<Array> {
    if device == Device::Cpu {
        return Ok(array);
    }
    let mut moved = Array { ctx: null_mut() };
    let code = with_stream(device, |s| {
        // SAFETY: both arrays are live and the output pointer is local.
        unsafe { mlx_copy(&raw mut moved, array, s) }
    });
    // SAFETY: the source wrapper is released once; a successful lazy copy retains its input.
    unsafe { mlx_array_free(array); }
    match code {
        Ok(0) if !moved.ctx.is_null() => Ok(moved),
        _ => {
            if !moved.ctx.is_null() {
                // SAFETY: the failed copy returned this owned wrapper.
                unsafe { mlx_array_free(moved); }
            }
            Err(Fault::Op)
        }
    }
}

fn load_safetensors(mut file: std::fs::File, device: &str) -> Checked<Vec<(String, Tensor)>> {
    let device = Device::parse(device)?;
    validate_safetensors_file(&file)?;
    file.seek(SeekFrom::Start(0)).map_err(|_| Fault::Op)?;
    let path = CString::new(format!("/dev/fd/{}", file.as_raw_fd())).map_err(|_| Fault::Buffer)?;
    init_mlx();
    let mut map = MapStringToArray { ctx: null_mut() };
    let mut metadata = MapStringToString { ctx: null_mut() };
    let code = with_stream(Device::Cpu, |s| {
        // SAFETY: both output pointers are local and the path string outlives the call.
        unsafe { mlx_load_safetensors(&raw mut map, &raw mut metadata, path.as_ptr(), s) }
    });
    let mut loaded: Vec<(String, Tensor)> = Vec::new();
    let mut failed = match code {
        Ok(0) if !map.ctx.is_null() => false,
        _ => true,
    };
    if !failed {
        // SAFETY: the map is live until freed below and the iterator walks it once.
        let iterator = unsafe { mlx_map_string_to_array_iterator_new(map) };
        if iterator.ctx.is_null() {
            failed = true;
        } else {
            loop {
                let mut key: *const c_char = std::ptr::null();
                let mut value = Array { ctx: null_mut() };
                // SAFETY: the iterator is live and the outputs are local.
                let status = unsafe { mlx_map_string_to_array_iterator_next(&raw mut key, &raw mut value, iterator) };
                if status == 2 {
                    break;
                }
                if status != 0 || key.is_null() || value.ctx.is_null() {
                    if !value.ctx.is_null() {
                        // SAFETY: the iterator produced this owned wrapper.
                        unsafe { mlx_array_free(value); }
                    }
                    failed = true;
                    break;
                }
                // SAFETY: MLX returns a NUL-terminated key valid while the map is alive.
                let name = unsafe { CStr::from_ptr(key) };
                match name.to_str() {
                    Ok(name) => {
                        let array = match copy_to_device(value, device) {
                            Ok(array) => array,
                            Err(_) => {
                                failed = true;
                                break;
                            }
                        };
                        loaded.push((name.to_string(), Tensor {
                            array, owner: thread::current().id(), device, ready: false,
                        }));
                    }
                    Err(_) => {
                        // SAFETY: this wrapper was produced by the iterator and is not stored.
                        unsafe { mlx_array_free(value); }
                        failed = true;
                        break;
                    }
                }
            }
            // SAFETY: the iterator is freed once after walking.
            unsafe { mlx_map_string_to_array_iterator_free(iterator); }
        }
    }
    if !map.ctx.is_null() {
        // SAFETY: the map is freed once after all values were copied out.
        unsafe { mlx_map_string_to_array_free(map); }
    }
    if !metadata.ctx.is_null() {
        // SAFETY: the metadata map is freed once.
        unsafe { mlx_map_string_to_string_free(metadata); }
    }
    if failed {
        return Err(Fault::Op);
    }
    Ok(loaded)
}

unsafe fn gather<T: Copy>(ptr: *const T, shape: &[usize], strides: &[usize]) -> Checked<Vec<T>> {
    let count = shape.iter().try_fold(1usize, |acc, &n| acc.checked_mul(n)).ok_or(Fault::Size)?;
    let mut out = Vec::with_capacity(count);
    for index in 0..count {
        let mut rem = index;
        let mut offset = 0usize;
        for i in (0..shape.len()).rev() {
            let dim = shape[i];
            if dim == 0 {
                return Err(Fault::Read);
            }
            let idx = rem % dim;
            rem /= dim;
            offset = offset.checked_add(idx.checked_mul(strides[i]).ok_or(Fault::Read)?).ok_or(Fault::Read)?;
        }
        // SAFETY: the caller validated the live evaluated buffer and the offsets use its strides.
        out.push(unsafe { *ptr.add(offset) });
    }
    Ok(out)
}

fn quant_options(bits: i64, group_size: i64) -> Checked<(OptionalInt, OptionalInt)> {
    if !matches!(bits, 4 | 5 | 6) || group_size <= 0 || group_size > i64::from(i32::MAX) {
        return Err(Fault::Shape);
    }
    Ok((OptionalInt { value: bits as i32, has_value: true },
        OptionalInt { value: group_size as i32, has_value: true }))
}

fn list(arg: Option<&V>) -> Checked<Vec<V>> {
    match arg {
        Some(V::List(items)) => Ok(items.clone()),
        Some(V::SharedList(items)) => Ok(items.as_ref().clone()),
        Some(V::DenseList(dense)) => Ok(dense.to_values()),
        _ => Err(Fault::List),
    }
}

fn text<'a>(arg: Option<&'a V>) -> Checked<&'a str> {
    match arg {
        Some(V::Str(value)) => Ok(value),
        Some(V::StrView(view)) => Ok(view.as_str()),
        _ => Err(Fault::Buffer),
    }
}

fn bytes<'a>(arg: Option<&'a V>) -> Checked<&'a [u8]> {
    match arg {
        Some(V::Bytes(value)) => Ok(value),
        Some(V::BytesView(view)) => Ok(view.as_slice()),
        _ => Err(Fault::Buffer),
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

    fn binary_tensor(&self, left: Option<&V>, right: Option<&V>, f: BinaryOp) -> Checked<Tensor> {
        let left = self.tensor(self.tensor_index(left)?)?;
        let right = self.tensor(self.tensor_index(right)?)?;
        left.binary(right, f)
    }

    fn unary_tensor(&self, input: Option<&V>, f: UnaryOp) -> Checked<Tensor> {
        self.tensor(self.tensor_index(input)?)?.unary(f)
    }

    pub(super) fn tensor_call(&mut self, op: RuntimeOp, args: &[Option<V>]) -> Checked<V> {
        let arg = |i: usize| args.get(i).and_then(Option::as_ref);
        if op == RuntimeOp::TensorEval {
            let index = self.tensor_index(arg(0))?;
            let owned = self.host_capabilities.get_mut(&index).ok_or(Fault::Closed)?;
            let HostCapability::Tensor(tensor) = &mut owned.value else { return Err(Fault::Handle) };
            tensor.eval()?;
            return Ok(V::Unit);
        }
        if op == RuntimeOp::TensorAsyncEval {
            let items = list(arg(0))?;
            let mut indices = Vec::with_capacity(items.len());
            for item in &items {
                indices.push(self.tensor_index(Some(item))?);
            }
            let mut tensors = Vec::with_capacity(indices.len());
            for index in indices {
                tensors.push(self.tensor(index)?);
            }
            Tensor::async_eval(&tensors)?;
            return Ok(V::Unit);
        }
        if op == RuntimeOp::TensorWait {
            let index = self.tensor_index(arg(0))?;
            let owned = self.host_capabilities.get_mut(&index).ok_or(Fault::Closed)?;
            let HostCapability::Tensor(tensor) = &mut owned.value else { return Err(Fault::Handle) };
            tensor.wait()?;
            return Ok(V::Unit);
        }
        if op == RuntimeOp::TensorClose || op == RuntimeOp::TensorCloseIfOpen {
            let index = match self.tensor_index(arg(0)) {
                Err(Fault::Closed) if op == RuntimeOp::TensorCloseIfOpen => return Ok(V::Unit),
                result => result?,
            };
            self.take_host_capability(index).ok_or(Fault::Closed)?;
            return Ok(V::Unit);
        }
        if op == RuntimeOp::TensorRead {
            return self.tensor(self.tensor_index(arg(0))?)?.read_f32();
        }
        if op == RuntimeOp::TensorReadU32 {
            return self.tensor(self.tensor_index(arg(0))?)?.read_u32();
        }
        if op == RuntimeOp::TensorToLeBytes {
            let bytes = self.tensor(self.tensor_index(arg(0))?)?.to_le_bytes()?;
            return Ok(V::Bytes(bytes.into()));
        }
        if op == RuntimeOp::TensorKvAppend {
            let (Some(V::Int(axis)), Some(V::Int(start))) = (arg(2), arg(3)) else { return Err(Fault::Axis) };
            let buffer_index = self.tensor_index(arg(0))?;
            let update_index = self.tensor_index(arg(1))?;
            if buffer_index == update_index {
                return Err(Fault::Handle);
            }
            let (update_array, update_device, update_dtype) = match &self.host_capabilities[&update_index].value {
                HostCapability::Tensor(tensor) => (tensor.array, tensor.device, tensor.dtype()),
                _ => return Err(Fault::Handle),
            };
            let owned = self.host_capabilities.get_mut(&buffer_index).ok_or(Fault::Closed)?;
            let HostCapability::Tensor(buffer) = &mut owned.value else { return Err(Fault::Handle) };
            if buffer.device != update_device || buffer.dtype() != update_dtype {
                return Err(Fault::Device);
            }
            // Borrowed view: ManuallyDrop keeps the update capability's array from being freed here.
            let update = std::mem::ManuallyDrop::new(Tensor { array: update_array, owner: thread::current().id(), device: update_device, ready: false });
            buffer.slice_update_inplace(&update, *axis, *start)?;
            return Ok(V::Unit);
        }
        if op == RuntimeOp::TensorSame {
            let a = self.tensor_index(arg(0))?;
            let b = self.tensor_index(arg(1))?;
            return Ok(V::Bool(a == b));
        }
        if op == RuntimeOp::TensorShape {
            let shape = self.tensor(self.tensor_index(arg(0))?)?.shape();
            return Ok(V::List(shape.into_iter().map(|n| V::Int(n as i64)).collect()));
        }
        if op == RuntimeOp::TensorDtype {
            let dtype = self.tensor(self.tensor_index(arg(0))?)?.dtype();
            return Ok(V::Str(Arc::from(dtype_name(dtype))));
        }
        if op == RuntimeOp::TensorDevice {
            let device = self.tensor(self.tensor_index(arg(0))?)?.device;
            return Ok(V::Str(Arc::from(device.name())));
        }
        let tensor = match op {
            RuntimeOp::TensorFromF32 => Tensor::from_f32(&list(arg(0))?, &list(arg(1))?, text(arg(2))?)?,
            RuntimeOp::TensorZeros => Tensor::zeros(&list(arg(0))?, text(arg(1))?, text(arg(2))?)?,
            RuntimeOp::TensorFromU32 => Tensor::from_u32(&list(arg(0))?, &list(arg(1))?, text(arg(2))?)?,
            RuntimeOp::TensorFromLeBytes => Tensor::from_le_bytes(&list(arg(0))?, text(arg(1))?, bytes(arg(2))?, text(arg(3))?)? ,
            RuntimeOp::TensorLoadSafetensors => {
                let Some(V::FsRoot(root)) = arg(0) else { return Err(Fault::Handle) };
                if !Arc::ptr_eq(&root.owner, &self.resource_owner) {
                    return Err(Fault::Owner);
                }
                let index = usize::try_from(root.id).ok().and_then(|id| id.checked_sub(1)).ok_or(Fault::Handle)?;
                let Some(HostCapability::Root(handle)) = self.host_capabilities.get(&index).map(|owned| &owned.value) else {
                    return Err(Fault::Closed);
                };
                let Some(V::Path(path)) = arg(1) else { return Err(Fault::Buffer) };
                let path = std::str::from_utf8(&path.bytes).map_err(|_| Fault::Buffer)?;
                if path.starts_with('/') || path.split('/').any(|part| part == ".." || part == "." || part.is_empty()) {
                    return Err(Fault::Buffer);
                }
                let file = handle.root().open_file(std::path::Path::new(path)).map_err(|_| Fault::Op)?;
                let loaded = load_safetensors(file, text(arg(2))?)?;
                let mut entries = BTreeMap::new();
                for (name, tensor) in loaded {
                    let id = self.push_host_capability(HostCapability::Tensor(tensor));
                    entries.insert(MapKey::Str(Arc::from(name)), V::Tensor(TensorValue { id, owner: Arc::clone(&self.resource_owner) }));
                }
                return Ok(V::Map(Arc::new(entries)));
            }
            RuntimeOp::TensorAdd => self.binary_tensor(arg(0), arg(1), mlx_add)?,
            RuntimeOp::TensorSub => self.binary_tensor(arg(0), arg(1), mlx_subtract)?,
            RuntimeOp::TensorMul => self.binary_tensor(arg(0), arg(1), mlx_multiply)?,
            RuntimeOp::TensorDiv => self.binary_tensor(arg(0), arg(1), mlx_divide)?,
            RuntimeOp::TensorMatmul => {
                let left = self.tensor(self.tensor_index(arg(0))?)?;
                let right = self.tensor(self.tensor_index(arg(1))?)?;
                left.check_pair(right)?;
                let mut array = Array { ctx: null_mut() };
                let code = with_stream(left.device, |s| {
                    // SAFETY: both arrays are live borrows and the output pointer is local.
                    unsafe { mlx_matmul(&raw mut array, left.array, right.array, s) }
                })?;
                left.adopt(code, array)?
            }
            RuntimeOp::TensorScale => {
                let factor = match arg(1) {
                    Some(V::Float(value)) => value.0 as f32,
                    _ => return Err(Fault::Nonfinite),
                };
                self.tensor(self.tensor_index(arg(0))?)?.scale(factor)?
            }
            RuntimeOp::TensorAstype => {
                let dtype = dtype_from(text(arg(1))?)?;
                self.tensor(self.tensor_index(arg(0))?)?.astype(dtype)?
            }
            RuntimeOp::TensorReshape => self.tensor(self.tensor_index(arg(0))?)?.reshape(&list(arg(1))?)? ,
            RuntimeOp::TensorTranspose => self.tensor(self.tensor_index(arg(0))?)?.transpose(&list(arg(1))?)? ,
            RuntimeOp::TensorBroadcastTo => self.tensor(self.tensor_index(arg(0))?)?.broadcast_to(&list(arg(1))?)? ,
            RuntimeOp::TensorSlice => {
                let (Some(V::Int(axis)), Some(V::Int(start)), Some(V::Int(stop))) = (arg(1), arg(2), arg(3)) else {
                    return Err(Fault::Axis);
                };
                self.tensor(self.tensor_index(arg(0))?)?.slice_axis(*axis, *start, *stop)?
            }
            RuntimeOp::TensorSliceUpdate => {
                let (Some(V::Int(axis)), Some(V::Int(start))) = (arg(2), arg(3)) else {
                    return Err(Fault::Axis);
                };
                let src = self.tensor(self.tensor_index(arg(0))?)?;
                let update = self.tensor(self.tensor_index(arg(1))?)?;
                src.slice_update_axis(update, *axis, *start)?
            }
            RuntimeOp::TensorConcatenate => {
                let items = list(arg(0))?;
                let axis = match arg(1) { Some(V::Int(value)) => *value, _ => return Err(Fault::Axis) };
                let mut indices = Vec::with_capacity(items.len());
                for item in &items {
                    indices.push(self.tensor_index(Some(item))?);
                }
                let mut parts = Vec::with_capacity(indices.len());
                for index in indices {
                    parts.push(self.tensor(index)?);
                }
                Tensor::concatenate(&parts, axis)?
            }
            RuntimeOp::TensorTake => {
                let axis = match arg(2) { Some(V::Int(value)) => *value, _ => return Err(Fault::Axis) };
                let input = self.tensor(self.tensor_index(arg(0))?)?;
                let indices = self.tensor(self.tensor_index(arg(1))?)?;
                input.take_axis(indices, axis)?
            }
            RuntimeOp::TensorNegative => self.unary_tensor(arg(0), mlx_negative)?,
            RuntimeOp::TensorExp => self.unary_tensor(arg(0), mlx_exp)?,
            RuntimeOp::TensorLog => self.unary_tensor(arg(0), mlx_log)?,
            RuntimeOp::TensorSqrt => self.unary_tensor(arg(0), mlx_sqrt)?,
            RuntimeOp::TensorRsqrt => self.unary_tensor(arg(0), mlx_rsqrt)?,
            RuntimeOp::TensorRepeat => {
                let (Some(V::Int(axis)), Some(V::Int(repeats))) = (arg(1), arg(2)) else {
                    return Err(Fault::Axis);
                };
                self.tensor(self.tensor_index(arg(0))?)?.repeat(*axis, *repeats)?
            }
            RuntimeOp::TensorTanh => self.unary_tensor(arg(0), mlx_tanh)?,
            RuntimeOp::TensorSigmoid => self.unary_tensor(arg(0), mlx_sigmoid)?,
            RuntimeOp::TensorSum | RuntimeOp::TensorMax | RuntimeOp::TensorArgmax => {
                let axis = match arg(1) { Some(V::Int(value)) => *value, _ => return Err(Fault::Axis) };
                self.tensor(self.tensor_index(arg(0))?)?.reduce(op, axis)?
            }
            RuntimeOp::TensorDequantize => {
                let (Some(V::Int(bits)), Some(V::Int(group_size))) = (arg(3), arg(4)) else { return Err(Fault::Shape) };
                let mode = text(arg(5))?;
                let weight = self.tensor(self.tensor_index(arg(0))?)?;
                let scales = self.tensor(self.tensor_index(arg(1))?)?;
                let biases = self.tensor(self.tensor_index(arg(2))?)?;
                weight.dequantize(scales, biases, *bits, *group_size, mode)?
            }
            RuntimeOp::TensorQuantizedMatmul => {
                let (Some(V::Bool(transpose)), Some(V::Int(bits)), Some(V::Int(group_size))) = (arg(4), arg(5), arg(6)) else {
                    return Err(Fault::Shape);
                };
                let mode = text(arg(7))?;
                let x = self.tensor(self.tensor_index(arg(0))?)?;
                let weight = self.tensor(self.tensor_index(arg(1))?)?;
                let scales = self.tensor(self.tensor_index(arg(2))?)?;
                let biases = self.tensor(self.tensor_index(arg(3))?)?;
                x.quantized_matmul(weight, scales, biases, *transpose, *bits, *group_size, mode)?
            }
            RuntimeOp::TensorSdpa => {
                let scale = match arg(3) {
                    Some(V::Float(value)) => value.0 as f32,
                    _ => return Err(Fault::Nonfinite),
                };
                let queries = self.tensor(self.tensor_index(arg(0))?)?;
                let keys = self.tensor(self.tensor_index(arg(1))?)?;
                let values = self.tensor(self.tensor_index(arg(2))?)?;
                let mask = self.tensor(self.tensor_index(arg(4))?)?;
                queries.sdpa(&keys, &values, scale, &mask)?
            }
            RuntimeOp::TensorSdpaWindowed => {
                let scale = match arg(3) {
                    Some(V::Float(value)) => value.0 as f32,
                    _ => return Err(Fault::Nonfinite),
                };
                let window = match arg(4) {
                    Some(V::Int(value)) => *value,
                    _ => return Err(Fault::Shape),
                };
                let queries = self.tensor(self.tensor_index(arg(0))?)?;
                let keys = self.tensor(self.tensor_index(arg(1))?)?;
                let values = self.tensor(self.tensor_index(arg(2))?)?;
                queries.sdpa_windowed(&keys, &values, scale, window)?
            }
            RuntimeOp::TensorRope => {
                let (Some(V::Int(dims)), Some(V::Float(base)), Some(V::Int(offset))) = (arg(1), arg(2), arg(3)) else {
                    return Err(Fault::Shape);
                };
                self.tensor(self.tensor_index(arg(0))?)?.rope(*dims, base.0 as f32, *offset)?
            }
            RuntimeOp::TensorCenteredRmsNorm => {
                let Some(V::Float(eps)) = arg(3) else { return Err(Fault::Shape) };
                let input = self.tensor(self.tensor_index(arg(0))?)?;
                let weight = self.tensor(self.tensor_index(arg(1))?)?;
                let ones = self.tensor(self.tensor_index(arg(2))?)?;
                input.centered_rms_norm(weight, ones, eps.0 as f32)?
            }
            RuntimeOp::TensorRmsNorm => {
                let Some(V::Float(eps)) = arg(1) else { return Err(Fault::Shape) };
                let input = self.tensor(self.tensor_index(arg(0))?)?;
                input.rms_norm_compiled(eps.0 as f32)?
            }
            RuntimeOp::TensorFastRmsNorm => {
                let Some(V::Float(eps)) = arg(1) else { return Err(Fault::Shape) };
                let input = self.tensor(self.tensor_index(arg(0))?)?;
                input.fast_rms_norm(None, eps.0 as f32)?
            }
            RuntimeOp::TensorFastRmsNormWeighted => {
                let Some(V::Float(eps)) = arg(2) else { return Err(Fault::Shape) };
                let input = self.tensor(self.tensor_index(arg(0))?)?;
                let weight = self.tensor(self.tensor_index(arg(1))?)?;
                input.fast_rms_norm(Some(weight), eps.0 as f32)?
            }
            RuntimeOp::TensorPrepareMlp => {
                let (Some(V::Float(post_eps)), Some(V::Float(pre_eps))) = (arg(5), arg(6)) else {
                    return Err(Fault::Shape);
                };
                let residual = self.tensor(self.tensor_index(arg(0))?)?;
                let attn = self.tensor(self.tensor_index(arg(1))?)?;
                let post_w = self.tensor(self.tensor_index(arg(2))?)?;
                let pre_w = self.tensor(self.tensor_index(arg(3))?)?;
                let ones = self.tensor(self.tensor_index(arg(4))?)?;
                let (hidden, mlp_in) = residual.prepare_mlp_input(attn, post_w, pre_w, ones,
                    post_eps.0 as f32, pre_eps.0 as f32)?;
                let hidden_id = self.push_host_capability(HostCapability::Tensor(hidden));
                let mlp_id = self.push_host_capability(HostCapability::Tensor(mlp_in));
                return Ok(V::List(vec![
                    V::Tensor(TensorValue { id: hidden_id, owner: Arc::clone(&self.resource_owner) }),
                    V::Tensor(TensorValue { id: mlp_id, owner: Arc::clone(&self.resource_owner) }),
                ]));
            }
            RuntimeOp::TensorFinishMlp => {
                let Some(V::Float(eps)) = arg(4) else { return Err(Fault::Shape) };
                let residual = self.tensor(self.tensor_index(arg(0))?)?;
                let mlp_out = self.tensor(self.tensor_index(arg(1))?)?;
                let post_w = self.tensor(self.tensor_index(arg(2))?)?;
                let ones = self.tensor(self.tensor_index(arg(3))?)?;
                residual.finish_mlp(mlp_out, post_w, ones, eps.0 as f32)?
            }
            _ => return Err(Fault::Closed),
        };
        let id = self.push_host_capability(HostCapability::Tensor(tensor));
        Ok(V::Tensor(TensorValue { id, owner: Arc::clone(&self.resource_owner) }))
    }
}

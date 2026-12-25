//! LAB-5 Step 1: Bounded offline autonomous superoptimizer for XSH's verified
//! scalar/Boolean indexed IR (`IntView` / `BoolView` / `ImmediateNode`).
//!
//! Semantics match `formal/Xsh/Core/Arith.lean` and `docs/design/egraph-feasibility.md`:
//! - Signed 64-bit checked arithmetic (`add`, `sub`, `mul`, `div`, `rem`, `neg`)
//! - Truncating division toward zero; `i64::MIN / -1` and `i64::MIN % -1` -> `Err(Overflow)`
//! - Strict left-to-right operand evaluation (left error masks right error)
//! - Short-circuit `and` / `or`
//! - Distinguished `TotalSlot` (verified immutable local slot, cannot fail) vs
//!   `MayFail` subexpression (can return `Overflow` or `DivByZero`).

use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
enum EvalErr {
    Overflow,
    DivByZero,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
enum Val {
    Int(i64),
    Bool(bool),
}

type Res = Result<Val, EvalErr>;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
enum IntOp {
    Add,
    Sub,
    Mul,
    Div,
    Rem,
    BitAnd,
}

impl fmt::Display for IntOp {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            IntOp::Add => write!(f, "+"),
            IntOp::Sub => write!(f, "-"),
            IntOp::Mul => write!(f, "*"),
            IntOp::Div => write!(f, "/"),
            IntOp::Rem => write!(f, "%"),
            IntOp::BitAnd => write!(f, "&"),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
enum CmpOp {
    Eq,
    Ne,
    Lt,
    Le,
    Gt,
    Ge,
}

impl fmt::Display for CmpOp {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            CmpOp::Eq => write!(f, "=="),
            CmpOp::Ne => write!(f, "!="),
            CmpOp::Lt => write!(f, "<"),
            CmpOp::Le => write!(f, "<="),
            CmpOp::Gt => write!(f, ">"),
            CmpOp::Ge => write!(f, ">="),
        }
    }
}

/// Verified indexed IR expression tree (`Int` / `Bool` rows).
#[derive(Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
enum Expr {
    IntConst(i64),
    BoolConst(bool),
    /// Verified immutable `IntSlot(idx)` — total, effect-free, cannot fail.
    IntSlot(u8),
    /// Verified immutable `BoolSlot(idx)` — total, effect-free, cannot fail.
    BoolSlot(u8),
    /// Arbitrary potentially-failing `Int` subexpression (models `1/0`, `MAX+1`, etc.).
    MayFailInt(u8),
    /// Arbitrary potentially-failing `Bool` subexpression.
    MayFailBool(u8),
    Neg(Box<Expr>),
    IntBin(IntOp, Box<Expr>, Box<Expr>),
    Cmp(CmpOp, Box<Expr>, Box<Expr>),
    Not(Box<Expr>),
    And(Box<Expr>, Box<Expr>),
    Or(Box<Expr>, Box<Expr>),
}

impl Expr {
    fn nodes(&self) -> usize {
        match self {
            Expr::IntConst(_)
            | Expr::BoolConst(_)
            | Expr::IntSlot(_)
            | Expr::BoolSlot(_)
            | Expr::MayFailInt(_)
            | Expr::MayFailBool(_) => 1,
            Expr::Neg(a) | Expr::Not(a) => 1 + a.nodes(),
            Expr::IntBin(_, a, b) | Expr::Cmp(_, a, b) | Expr::And(a, b) | Expr::Or(a, b) => {
                1 + a.nodes() + b.nodes()
            }
        }
    }

    /// Weighted dynamic op cost approximating XSH `ImmediateNode` + `IntBoolOp` cost:
    /// div/rem=6, mul=3, add/sub/neg/cmp=2, not/and/or=2, slot=1, const=1.
    fn op_cost(&self) -> usize {
        match self {
            Expr::IntConst(_) | Expr::BoolConst(_) => 1,
            Expr::IntSlot(_) | Expr::BoolSlot(_) | Expr::MayFailInt(_) | Expr::MayFailBool(_) => 1,
            Expr::Neg(a) | Expr::Not(a) => 2 + a.op_cost(),
            Expr::IntBin(op, a, b) => {
                let w = match op {
                    IntOp::Div | IntOp::Rem => 6,
                    IntOp::Mul => 3,
                    IntOp::Add | IntOp::Sub => 2,
                    IntOp::BitAnd => 1,
                };
                w + a.op_cost() + b.op_cost()
            }
            Expr::Cmp(_, a, b) | Expr::And(a, b) | Expr::Or(a, b) => 2 + a.op_cost() + b.op_cost(),
        }
    }

    fn is_bool(&self) -> bool {
        matches!(
            self,
            Expr::BoolConst(_)
                | Expr::BoolSlot(_)
                | Expr::MayFailBool(_)
                | Expr::Cmp(_, _, _)
                | Expr::Not(_)
                | Expr::And(_, _)
                | Expr::Or(_, _)
        )
    }

    fn uses_may_fail(&self) -> bool {
        match self {
            Expr::MayFailInt(_) | Expr::MayFailBool(_) => true,
            Expr::Neg(a) | Expr::Not(a) => a.uses_may_fail(),
            Expr::IntBin(_, a, b) | Expr::Cmp(_, a, b) | Expr::And(a, b) | Expr::Or(a, b) => {
                a.uses_may_fail() || b.uses_may_fail()
            }
            _ => false,
        }
    }
}

impl fmt::Display for Expr {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Expr::IntConst(v) => write!(f, "{v}"),
            Expr::BoolConst(b) => write!(f, "{b}"),
            Expr::IntSlot(i) => write!(f, "x{i}"),
            Expr::BoolSlot(i) => write!(f, "b{i}"),
            Expr::MayFailInt(i) => write!(f, "e{i}"),
            Expr::MayFailBool(i) => write!(f, "p{i}"),
            Expr::Neg(a) => write!(f, "(-{a})"),
            Expr::IntBin(op, a, b) => write!(f, "({a} {op} {b})"),
            Expr::Cmp(op, a, b) => write!(f, "({a} {op} {b})"),
            Expr::Not(a) => write!(f, "(!{a})"),
            Expr::And(a, b) => write!(f, "({a} and {b})"),
            Expr::Or(a, b) => write!(f, "({a} or {b})"),
        }
    }
}

/// Exact XSH checked signed 64-bit integer arithmetic (`formal/Xsh/Core/Arith.lean`).
fn checked_int_binary(op: IntOp, l: i64, r: i64) -> Result<i64, EvalErr> {
    match op {
        IntOp::Add => l.checked_add(r).ok_or(EvalErr::Overflow),
        IntOp::Sub => l.checked_sub(r).ok_or(EvalErr::Overflow),
        IntOp::Mul => l.checked_mul(r).ok_or(EvalErr::Overflow),
        IntOp::Div => {
            if r == 0 {
                Err(EvalErr::DivByZero)
            } else {
                l.checked_div(r).ok_or(EvalErr::Overflow)
            }
        }
        IntOp::Rem => {
            if r == 0 {
                Err(EvalErr::DivByZero)
            } else {
                // XSH matches Rust/Lean: i64::MIN % -1 is Overflow.
                l.checked_rem(r).ok_or(EvalErr::Overflow)
            }
        }
        IntOp::BitAnd => Ok(l & r),
    }
}

#[derive(Clone, Copy)]
struct Env {
    int_slots: [i64; 3],
    bool_slots: [bool; 2],
    may_fail_int: [Result<i64, EvalErr>; 2],
    may_fail_bool: [Result<bool, EvalErr>; 2],
}

fn eval(expr: &Expr, env: &Env) -> Res {
    match expr {
        Expr::IntConst(v) => Ok(Val::Int(*v)),
        Expr::BoolConst(b) => Ok(Val::Bool(*b)),
        Expr::IntSlot(i) => Ok(Val::Int(env.int_slots[*i as usize])),
        Expr::BoolSlot(i) => Ok(Val::Bool(env.bool_slots[*i as usize])),
        Expr::MayFailInt(i) => env.may_fail_int[*i as usize].map(Val::Int),
        Expr::MayFailBool(i) => env.may_fail_bool[*i as usize].map(Val::Bool),
        Expr::Neg(a) => match eval(a, env)? {
            Val::Int(v) => v.checked_neg().map(Val::Int).ok_or(EvalErr::Overflow),
            _ => unreachable!(),
        },
        Expr::IntBin(op, a, b) => {
            // Strict left-to-right evaluation!
            let Val::Int(l) = eval(a, env)? else { unreachable!() };
            let Val::Int(r) = eval(b, env)? else { unreachable!() };
            checked_int_binary(*op, l, r).map(Val::Int)
        }
        Expr::Cmp(op, a, b) => {
            let Val::Int(l) = eval(a, env)? else { unreachable!() };
            let Val::Int(r) = eval(b, env)? else { unreachable!() };
            let b = match op {
                CmpOp::Eq => l == r,
                CmpOp::Ne => l != r,
                CmpOp::Lt => l < r,
                CmpOp::Le => l <= r,
                CmpOp::Gt => l > r,
                CmpOp::Ge => l >= r,
            };
            Ok(Val::Bool(b))
        }
        Expr::Not(a) => match eval(a, env)? {
            Val::Bool(b) => Ok(Val::Bool(!b)),
            _ => unreachable!(),
        },
        Expr::And(a, b) => match eval(a, env)? {
            Val::Bool(false) => Ok(Val::Bool(false)), // short-circuit
            Val::Bool(true) => eval(b, env),
            _ => unreachable!(),
        },
        Expr::Or(a, b) => match eval(a, env)? {
            Val::Bool(true) => Ok(Val::Bool(true)), // short-circuit
            Val::Bool(false) => eval(b, env),
            _ => unreachable!(),
        },
    }
}

/// Immutable independent evaluator over Lean ArithCases edge grid + 10,000 seeded PRNG vectors.
struct ImmutableEvaluator {
    envs: Vec<Env>,
}

impl ImmutableEvaluator {
    fn new() -> Self {
        let edges: &[i64] = &[
            i64::MIN,
            i64::MIN + 1,
            -1000,
            -7,
            -2,
            -1,
            0,
            1,
            2,
            7,
            1000,
            i64::MAX - 1,
            i64::MAX,
        ];
        let fail_ints: &[Result<i64, EvalErr>] = &[
            Ok(0),
            Ok(1),
            Ok(-1),
            Ok(i64::MIN),
            Ok(i64::MAX),
            Err(EvalErr::Overflow),
            Err(EvalErr::DivByZero),
        ];
        let fail_bools: &[Result<bool, EvalErr>] = &[
            Ok(false),
            Ok(true),
            Err(EvalErr::Overflow),
            Err(EvalErr::DivByZero),
        ];

        let mut envs = Vec::new();
        // 1. Exhaustive 2-var edge grid (13 x 13 = 169) x bools + may-fail corners
        for (idx, &x0) in edges.iter().enumerate() {
            for (jdx, &x1) in edges.iter().enumerate() {
                let x2 = edges[(idx + jdx * 3) % edges.len()];
                envs.push(Env {
                    int_slots: [x0, x1, x2],
                    bool_slots: [idx % 2 == 0, jdx % 2 == 0],
                    may_fail_int: [
                        fail_ints[(idx + jdx) % fail_ints.len()],
                        fail_ints[(idx * 3 + jdx) % fail_ints.len()],
                    ],
                    may_fail_bool: [
                        fail_bools[(idx + jdx) % fail_bools.len()],
                        fail_bools[(idx * 2 + jdx + 1) % fail_bools.len()],
                    ],
                });
            }
        }
        // 2. Exhaustive 3-var corner triples for associativity/overflow counterexamples
        let corners: &[i64] = &[i64::MIN, -2, -1, 0, 1, 2, i64::MAX];
        for &x0 in corners {
            for &x1 in corners {
                for &x2 in corners {
                    envs.push(Env {
                        int_slots: [x0, x1, x2],
                        bool_slots: [x0 >= 0, x1 >= 0],
                        may_fail_int: [Ok(x0), Err(EvalErr::DivByZero)],
                        may_fail_bool: [Ok(x0 == 0), Err(EvalErr::Overflow)],
                    });
                }
            }
        }
        // 3. Exhaustive may-fail pairs (7 x 7 + 4 x 4)
        for &fi0 in fail_ints {
            for &fi1 in fail_ints {
                envs.push(Env {
                    int_slots: [0, 1, -1],
                    bool_slots: [false, true],
                    may_fail_int: [fi0, fi1],
                    may_fail_bool: [Ok(false), Ok(true)],
                });
            }
        }
        for &fb0 in fail_bools {
            for &fb1 in fail_bools {
                envs.push(Env {
                    int_slots: [0, 1, -1],
                    bool_slots: [false, true],
                    may_fail_int: [Ok(0), Ok(1)],
                    may_fail_bool: [fb0, fb1],
                });
            }
        }
        // 4. Deterministic splitmix64 PRNG (10,000 vectors, pinned seed)
        let mut state: u64 = 0x5853_485F_5349_4E47;
        let mut next_u64 = || {
            state = state.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = state;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            z ^ (z >> 31)
        };
        for _ in 0..10_000 {
            let x0 = next_u64() as i64;
            let x1 = next_u64() as i64;
            let x2 = next_u64() as i64;
            let b0 = (next_u64() & 1) != 0;
            let b1 = (next_u64() & 1) != 0;
            let f0 = match next_u64() % 5 {
                0 => Err(EvalErr::Overflow),
                1 => Err(EvalErr::DivByZero),
                _ => Ok(x0),
            };
            let f1 = match next_u64() % 5 {
                0 => Err(EvalErr::Overflow),
                1 => Err(EvalErr::DivByZero),
                _ => Ok(x1),
            };
            let p0 = match next_u64() % 4 {
                0 => Err(EvalErr::Overflow),
                1 => Err(EvalErr::DivByZero),
                _ => Ok(b0),
            };
            let p1 = match next_u64() % 4 {
                0 => Err(EvalErr::Overflow),
                1 => Err(EvalErr::DivByZero),
                _ => Ok(b1),
            };
            envs.push(Env {
                int_slots: [x0, x1, x2],
                bool_slots: [b0, b1],
                may_fail_int: [f0, f1],
                may_fail_bool: [p0, p1],
            });
        }

        Self { envs }
    }

    /// Returns `Ok(())` iff `lhs` and `rhs` agree on ALL environments (exact value + error).
    fn check_equiv(&self, lhs: &Expr, rhs: &Expr) -> Result<(), (usize, Res, Res)> {
        if lhs.is_bool() != rhs.is_bool() {
            return Err((0, Ok(Val::Bool(false)), Ok(Val::Int(0))));
        }
        for (idx, env) in self.envs.iter().enumerate() {
            let a = eval(lhs, env);
            let b = eval(rhs, env);
            if a != b {
                return Err((idx, a, b));
            }
        }
        Ok(())
    }

    /// Fingerprint of an expression over the first 64 discriminating envs for fast e-class hashing.
    fn fingerprint(&self, expr: &Expr) -> Vec<Res> {
        // Sample 64 high-entropy corner envs (indices spanning edges, corners, may-fail)
        let mut out = Vec::with_capacity(64);
        let step = (self.envs.len() / 64).max(1);
        for i in 0..64 {
            out.push(eval(expr, &self.envs[(i * step) % self.envs.len()]));
        }
        out
    }
}

fn verify_controls(ev: &ImmutableEvaluator) {
    use CmpOp::*;
    use Expr::*;
    use IntOp::*;

    // 5 Negative controls (MUST be rejected!)
    let neg_controls: Vec<(&str, Expr, Expr)> = vec![
        (
            "checked add reassociation (x0 + x1) + x2 -> x0 + (x1 + x2)",
            IntBin(Add, Box::new(IntBin(Add, Box::new(IntSlot(0)), Box::new(IntSlot(1)))), Box::new(IntSlot(2))),
            IntBin(Add, Box::new(IntSlot(0)), Box::new(IntBin(Add, Box::new(IntSlot(1)), Box::new(IntSlot(2))))),
        ),
        (
            "checked mul-div cancellation (x0 * 2) / 2 -> x0",
            IntBin(Div, Box::new(IntBin(Mul, Box::new(IntSlot(0)), Box::new(IntConst(2)))), Box::new(IntConst(2))),
            IntSlot(0),
        ),
        (
            "may-fail self-subtraction e0 - e0 -> 0",
            IntBin(Sub, Box::new(MayFailInt(0)), Box::new(MayFailInt(0))),
            IntConst(0),
        ),
        (
            "may-fail boolean commutation p0 and p1 -> p1 and p0",
            And(Box::new(MayFailBool(0)), Box::new(MayFailBool(1))),
            And(Box::new(MayFailBool(1)), Box::new(MayFailBool(0))),
        ),
        (
            "may-fail multiply by zero e0 * 0 -> 0",
            IntBin(Mul, Box::new(MayFailInt(0)), Box::new(IntConst(0))),
            IntConst(0),
        ),
        (
            "signed rem == 1 vs bitand == 1 (x0 % 2) == 1 -> (x0 & 1) == 1 (fails on -1)",
            Cmp(Eq, Box::new(IntBin(Rem, Box::new(IntSlot(0)), Box::new(IntConst(2)))), Box::new(IntConst(1))),
            Cmp(Eq, Box::new(IntBin(BitAnd, Box::new(IntSlot(0)), Box::new(IntConst(1)))), Box::new(IntConst(1))),
        ),
        (
            "rem by -1 -> 0 (fails on i64::MIN % -1 = Overflow)",
            IntBin(Rem, Box::new(IntSlot(0)), Box::new(IntConst(-1))),
            IntConst(0),
        ),
    ];

    println!("=== NEGATIVE CONTROLS (must all be REJECTED) ===");
    for (name, lhs, rhs) in neg_controls {
        match ev.check_equiv(&lhs, &rhs) {
            Ok(()) => panic!("CONTROL FAILURE: unsound rewrite was admitted: {name}"),
            Err((idx, a, b)) => {
                println!("  [PASS-REJECTED] {name} (env#{idx}: lhs={a:?}, rhs={b:?})");
            }
        }
    }

    // 3 Positive controls (MUST be admitted!)
    let pos_controls: Vec<(&str, Expr, Expr)> = vec![
        ("double negation !!b0 -> b0", Not(Box::new(Not(Box::new(BoolSlot(0))))), BoolSlot(0)),
        ("add zero x0 + 0 -> x0", IntBin(Add, Box::new(IntSlot(0)), Box::new(IntConst(0))), IntSlot(0)),
        ("total slot self-eq x0 == x0 -> true", Cmp(Eq, Box::new(IntSlot(0)), Box::new(IntSlot(0))), BoolConst(true)),
    ];

    println!("=== POSITIVE CONTROLS (must all be ADMITTED) ===");
    for (name, lhs, rhs) in pos_controls {
        match ev.check_equiv(&lhs, &rhs) {
            Ok(()) => println!("  [PASS-ADMITTED] {name}"),
            Err((idx, a, b)) => panic!("CONTROL FAILURE: valid rewrite rejected: {name} (env#{idx}: {a:?} vs {b:?})"),
        }
    }
}

fn has_reducible_proper_subexpr(e: &Expr, reducible: &BTreeSet<Expr>) -> bool {
    let check = |sub: &Expr| reducible.contains(sub) || has_reducible_proper_subexpr(sub, reducible);
    match e {
        Expr::IntConst(_)
        | Expr::BoolConst(_)
        | Expr::IntSlot(_)
        | Expr::BoolSlot(_)
        | Expr::MayFailInt(_)
        | Expr::MayFailBool(_) => false,
        Expr::Neg(a) | Expr::Not(a) => check(a),
        Expr::IntBin(_, a, b) | Expr::Cmp(_, a, b) | Expr::And(a, b) | Expr::Or(a, b) => {
            check(a) || check(b)
        }
    }
}

fn main() {
    let ev = ImmutableEvaluator::new();
    println!("ImmutableEvaluator initialized with {} environments (edge grid + corners + may-fail + 10,000 PRNG).", ev.envs.len());
    verify_controls(&ev);

    // Build bounded enumerative candidate pool (Souper/egg-style equivalence classes)
    use CmpOp::*;
    use Expr::*;
    use IntOp::*;

    let int_atoms = vec![
        IntSlot(0),
        IntSlot(1),
        IntConst(0),
        IntConst(1),
        IntConst(-1),
        IntConst(2),
        IntConst(3),
        IntConst(4),
    ];
    let bool_atoms = vec![BoolSlot(0), BoolSlot(1), BoolConst(false), BoolConst(true)];

    let mut int_exprs: Vec<Expr> = int_atoms.clone();
    let mut bool_exprs: Vec<Expr> = bool_atoms.clone();

    // Depth-1 expressions
    for a in &int_atoms {
        if !matches!(a, IntConst(_)) {
            int_exprs.push(Neg(Box::new(a.clone())));
        }
    }
    for &op in &[Add, Sub, Mul, Div, Rem, BitAnd] {
        for a in &int_atoms {
            for b in &int_atoms {
                if matches!((a, b), (IntConst(_), IntConst(_))) {
                    continue;
                }
                int_exprs.push(IntBin(op, Box::new(a.clone()), Box::new(b.clone())));
            }
        }
    }
    for &op in &[Eq, Ne, Lt, Le, Gt, Ge] {
        for a in &int_atoms {
            for b in &int_atoms {
                if matches!((a, b), (IntConst(_), IntConst(_))) {
                    continue;
                }
                bool_exprs.push(Cmp(op, Box::new(a.clone()), Box::new(b.clone())));
            }
        }
    }
    for a in &bool_atoms {
        if !matches!(a, BoolConst(_)) {
            bool_exprs.push(Not(Box::new(a.clone())));
        }
    }
    for a in &bool_atoms {
        for b in &bool_atoms {
            if matches!((a, b), (BoolConst(_), BoolConst(_))) {
                continue;
            }
            bool_exprs.push(And(Box::new(a.clone()), Box::new(b.clone())));
            bool_exprs.push(Or(Box::new(a.clone()), Box::new(b.clone())));
        }
    }

    // Depth-2 targeted templates: !(cmp), compound cmps, (d1_int cmp 0), double-neg, rem/div/bitand
    let d1_ints: Vec<Expr> = int_exprs.clone();
    let d1_bools: Vec<Expr> = bool_exprs.clone();

    for e in &d1_bools {
        if e.nodes() <= 3 && !matches!(e, BoolConst(_)) {
            bool_exprs.push(Not(Box::new(e.clone())));
        }
    }
    let cmp_subset: Vec<Expr> = d1_bools
        .iter()
        .filter(|e| matches!(e, Cmp(_, a, b) if matches!((a.as_ref(), b.as_ref()), (IntSlot(0), IntSlot(1)))))
        .cloned()
        .collect();
    for a in &cmp_subset {
        for b in &cmp_subset {
            bool_exprs.push(And(Box::new(a.clone()), Box::new(b.clone())));
            bool_exprs.push(Or(Box::new(a.clone()), Box::new(b.clone())));
        }
    }
    for a in &d1_ints {
        if a.nodes() <= 3 && !matches!(a, IntConst(_)) {
            int_exprs.push(Neg(Box::new(a.clone())));
            for &op in &[Eq, Ne, Lt, Le, Gt, Ge] {
                bool_exprs.push(Cmp(op, Box::new(a.clone()), Box::new(IntConst(0))));
            }
        }
    }

    let int_set: BTreeSet<Expr> = int_exprs.into_iter().collect();
    let bool_set: BTreeSet<Expr> = bool_exprs.into_iter().collect();
    println!(
        "\nEnumerated candidate pool: {} Int expressions, {} Bool expressions.",
        int_set.len(),
        bool_set.len()
    );

    let mut discovered_rules: Vec<(Expr, Expr, usize, usize)> = Vec::new();
    let mut reducible_lhs: BTreeSet<Expr> = BTreeSet::new();
    let mut rejected_fp_collisions = 0usize;

    for (label, pool) in [("Int", &int_set), ("Bool", &bool_set)] {
        let mut classes: BTreeMap<Vec<Res>, Vec<&Expr>> = BTreeMap::new();
        for e in pool {
            classes.entry(ev.fingerprint(e)).or_default().push(e);
        }
        let mut class_wins = 0usize;
        for members in classes.values() {
            if members.len() < 2 {
                continue;
            }
            let best = *members
                .iter()
                .min_by_key(|e| (e.op_cost(), e.nodes(), e.to_string().len()))
                .unwrap();
            for &cand in members {
                if cand == best {
                    continue;
                }
                if cand.op_cost() <= best.op_cost() && cand.nodes() <= best.nodes() {
                    continue;
                }
                match ev.check_equiv(cand, best) {
                    Ok(()) => {
                        let op_saved = cand.op_cost().saturating_sub(best.op_cost());
                        let node_saved = cand.nodes().saturating_sub(best.nodes());
                        if op_saved > 0 || node_saved > 0 {
                            reducible_lhs.insert(cand.clone());
                            discovered_rules.push((cand.clone(), best.clone(), op_saved, node_saved));
                            class_wins += 1;
                        }
                    }
                    Err(_) => {
                        rejected_fp_collisions += 1;
                    }
                }
            }
        }
        println!(
            "  [{label}] {} equivalence classes -> {} empirically equivalent strictly-cheaper rewrites (10,577 finite envs)",
            classes.len(),
            class_wins
        );
    }
    println!("  Fingerprint collisions caught by full 10,577-env oracle: {rejected_fp_collisions}");

    // Extract candidate rewrite basis (drop composite rules whose proper subexpr is already reducible)
    let mut basis: Vec<(Expr, Expr, usize, usize)> = discovered_rules
        .iter()
        .filter(|(lhs, _, _, _)| !lhs.uses_may_fail() && !has_reducible_proper_subexpr(lhs, &reducible_lhs))
        // Keep canonical x0/b0 symmetry (skip mirror x1-only copies)
        .filter(|(lhs, _, _, _)| {
            let s = lhs.to_string();
            !(s.contains("x1") && !s.contains("x0")) && !(s.contains("b1") && !s.contains("b0"))
        })
        .cloned()
        .collect();

    basis.sort_by(|a, b| {
        b.2.cmp(&a.2)
            .then_with(|| b.3.cmp(&a.3))
            .then_with(|| a.0.nodes().cmp(&b.0.nodes()))
            .then_with(|| a.0.to_string().cmp(&b.0.to_string()))
    });

    // Audit the 196-rule basis:
    // 1. How many survive replacing TotalSlot x0/b0 with arbitrary MayFailInt(0)/MayFailBool(0)?
    // 2. How many are commuted/symmetric variants of another rule in the basis?
    // 3. How many are instances of the same operator-skeleton family (constants abstracted)?
    fn to_may_fail(e: &Expr) -> Expr {
        match e {
            Expr::IntSlot(i) => Expr::MayFailInt(*i),
            Expr::BoolSlot(i) => Expr::MayFailBool(*i),
            Expr::Neg(a) => Expr::Neg(Box::new(to_may_fail(a))),
            Expr::Not(a) => Expr::Not(Box::new(to_may_fail(a))),
            Expr::IntBin(op, a, b) => Expr::IntBin(*op, Box::new(to_may_fail(a)), Box::new(to_may_fail(b))),
            Expr::Cmp(op, a, b) => Expr::Cmp(*op, Box::new(to_may_fail(a)), Box::new(to_may_fail(b))),
            Expr::And(a, b) => Expr::And(Box::new(to_may_fail(a)), Box::new(to_may_fail(b))),
            Expr::Or(a, b) => Expr::Or(Box::new(to_may_fail(a)), Box::new(to_may_fail(b))),
            other => other.clone(),
        }
    }
    fn skeleton(e: &Expr) -> String {
        match e {
            Expr::IntConst(0) => "0".to_string(),
            Expr::IntConst(1) => "1".to_string(),
            Expr::IntConst(-1) => "-1".to_string(),
            Expr::IntConst(_) => "K".to_string(),
            Expr::BoolConst(b) => format!("{b}"),
            Expr::IntSlot(i) => format!("x{i}"),
            Expr::BoolSlot(i) => format!("b{i}"),
            Expr::MayFailInt(i) => format!("e{i}"),
            Expr::MayFailBool(i) => format!("p{i}"),
            Expr::Neg(a) => format!("(-{})", skeleton(a)),
            Expr::Not(a) => format!("(!{})", skeleton(a)),
            Expr::IntBin(op, a, b) => format!("({} {op} {})", skeleton(a), skeleton(b)),
            Expr::Cmp(op, a, b) => format!("({} {op} {})", skeleton(a), skeleton(b)),
            Expr::And(a, b) => format!("({} and {})", skeleton(a), skeleton(b)),
            Expr::Or(a, b) => format!("({} or {})", skeleton(a), skeleton(b)),
        }
    }
    fn commute_top(e: &Expr) -> Option<Expr> {
        match e {
            Expr::IntBin(op @ (IntOp::Add | IntOp::Mul | IntOp::BitAnd), a, b) => {
                Some(Expr::IntBin(*op, b.clone(), a.clone()))
            }
            Expr::Cmp(op, a, b) => {
                let flipped = match op {
                    CmpOp::Eq => CmpOp::Eq,
                    CmpOp::Ne => CmpOp::Ne,
                    CmpOp::Lt => CmpOp::Gt,
                    CmpOp::Le => CmpOp::Ge,
                    CmpOp::Gt => CmpOp::Lt,
                    CmpOp::Ge => CmpOp::Le,
                };
                Some(Expr::Cmp(flipped, b.clone(), a.clone()))
            }
            _ => None,
        }
    }

    let basis_lhs_set: BTreeSet<Expr> = basis.iter().map(|(l, _, _, _)| l.clone()).collect();
    let mut may_fail_empirical = 0usize;
    let mut total_slot_only = 0usize;
    let mut commuted_pairs = 0usize;
    let mut families: BTreeSet<String> = BTreeSet::new();
    let mut multi_use_lhs = 0usize;

    fn slot_uses(e: &Expr) -> usize {
        match e {
            Expr::IntSlot(_) | Expr::BoolSlot(_) => 1,
            Expr::Neg(a) | Expr::Not(a) => slot_uses(a),
            Expr::IntBin(_, a, b) | Expr::Cmp(_, a, b) | Expr::And(a, b) | Expr::Or(a, b) => {
                slot_uses(a) + slot_uses(b)
            }
            _ => 0,
        }
    }

    for (lhs, rhs, _, _) in &basis {
        let mf_l = to_may_fail(lhs);
        let mf_r = to_may_fail(rhs);
        // Also require single-use on both sides for effect/failure count preservation
        let single_use = slot_uses(lhs) <= 1 && slot_uses(rhs) <= 1;
        if single_use && ev.check_equiv(&mf_l, &mf_r).is_ok() {
            may_fail_empirical += 1;
        } else {
            total_slot_only += 1;
            if slot_uses(lhs) > 1 {
                multi_use_lhs += 1;
            }
        }
        if let Some(swapped) = commute_top(lhs)
            && swapped != *lhs
            && basis_lhs_set.contains(&swapped)
            && lhs < &swapped
        {
            commuted_pairs += 1;
        }
        families.insert(format!("{} ==> {}", skeleton(lhs), skeleton(rhs)));
    }

    println!(
        "\n=== EMPIRICALLY EQUIVALENT CANDIDATE BASIS ({} rules, collapsed from {} total; NOT universally proved) ===",
        basis.len(),
        discovered_rules.len()
    );
    println!("=== PHASE III BASIS IRREDUCIBILITY & SOUNDNESS AUDIT ===");
    println!("  Total basis rules (no reducible proper subexpr): {}", basis.len());
    println!("  Single-use & MayFail-safe (empirical, 10,577 envs): {may_fail_empirical}");
    println!("  Requires total/effect-free slot (or repeats slot): {total_slot_only} (of which multi-use LHS: {multi_use_lhs})");
    println!("  Top-level commuted duplicate pairs within basis: {commuted_pairs}");
    println!("  Distinct constant-abstracted rule skeletons: {}", families.len());
    println!("  Note: Empirical equivalence over 10,577 finite environments is NOT universal proof.");
    println!("        Only `RemPow2BitAnd.lean` (kernel-checked in Lean v4.35.0) is SPEC_PROVED.");
    println!("-- Int & strength-reduction rules --");
    for (lhs, rhs, op_saved, node_saved) in &basis {
        let s = format!("{lhs} ==> {rhs}");
        if !lhs.is_bool() || s.contains('%') || s.contains('&') || s.contains('/') || s.contains('*') || s.contains("(!(") {
            println!("  [op-{op_saved}, nodes-{node_saved}]  {lhs}  ==>  {rhs}");
        }
    }
}

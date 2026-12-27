use std::collections::{BTreeMap, BTreeSet, HashSet};
use std::io::{self, BufRead};
use xsh::frontend::source::{SourceId, Span};
use xsh::frontend::syntax::arena::{
    ArenaCallArgKind, ArenaChild, ArenaCommand, ArenaCommandArg, ArenaCommandArgKind,
    ArenaEnvAssignmentValue, ArenaExprKind, ArenaExprOrRun, ArenaRedirectionTarget,
    ArenaRunTailOperand, ArenaSpawnTarget, ArenaStmtKind, AstArena, RunFormId, SugarView,
};
use xsh::frontend::syntax::parser::Parser;

#[derive(Default)]
struct Sites {
    rows: BTreeMap<(usize, usize, &'static str, &'static str), String>,
    runs: HashSet<RunFormId>,
    malformed: BTreeSet<String>,
}

impl Sites {
    fn insert(&mut self, source: &str, span: Span, role: &'static str, kind: &'static str) {
        if span.source_id != SourceId::new(0) {
            self.malformed.insert(format!("non-source span {:?} {role} {kind}", span));
            return;
        }
        let Some(text) = source.get(span.range()) else {
            self.malformed.insert(format!("bad byte range {:?} {role} {kind}", span));
            return;
        };
        if !text.starts_with('@') {
            self.malformed.insert(format!("non-splice source {:?} {role} {kind}", text));
            return;
        }
        self.rows.insert((span.start(), span.end(), role, kind), text.to_owned());
    }

    fn arg(&mut self, a: &AstArena, source: &str, arg: &ArenaCommandArg, role: &'static str) {
        match arg.kind {
            ArenaCommandArgKind::SpliceName(name) => {
                let span = a.span(arg.span);
                let text = source.get(span.range()).unwrap_or_default();
                if text.strip_prefix('@').map(str::trim) != Some(name.as_str().as_str()) {
                    self.malformed.insert(format!("splice name/span disagrees: {text:?} {name}"));
                    return;
                }
                self.insert(source, span, role, "name");
            }
            ArenaCommandArgKind::SpliceExpr(expr) => {
                let kind = if matches!(a.expr(expr).kind, ArenaExprKind::GlobStr(_)) {
                    "glob"
                } else {
                    "expr"
                };
                self.insert(source, a.span(arg.span), role, kind);
            }
            _ => {}
        }
    }

    fn run(&mut self, a: &AstArena, source: &str, run: RunFormId) {
        if !self.runs.insert(run) { return; }
        for seg in a.run_segments(a.run_form(run).segments) {
            self.arg(a, source, &seg.target, "run-target");
            for env in a.env_assignments(seg.env) {
                if let ArenaEnvAssignmentValue::CommandArg(ref arg) = env.value {
                    self.arg(a, source, arg, "env-operand");
                }
            }
            for tail in a.run_tail_operands(seg.tail) {
                match *tail {
                    ArenaRunTailOperand::Argument(id) => self.arg(a, source, a.command_arg(id), "run-argument"),
                    ArenaRunTailOperand::Redirection(id) => match &a.redirection(id).target {
                        ArenaRedirectionTarget::Path(arg) | ArenaRedirectionTarget::Fd(arg) => {
                            self.arg(a, source, arg, "redirect-operand");
                        }
                    },
                }
            }
        }
    }

    fn value(&mut self, a: &AstArena, source: &str, value: ArenaExprOrRun) {
        if let ArenaExprOrRun::Run(run) = value { self.run(a, source, run); }
    }
}

fn inspect(source: &str) -> Result<Sites, String> {
    let parsed = Parser::parse_source_arena_only(SourceId::new(0), source);
    if !parsed.diagnostics.is_empty() {
        return Err(parsed.diagnostics.iter().map(|d| {
            format!("{}: {}", d.code.map(|c| c.name()).unwrap_or("none"), d.message)
        }).collect::<Vec<_>>().join(" | "));
    }
    let p = parsed.arena;
    p.symbol_owner().with_current(|| {
        let a = &p.arena;
        let mut sites = Sites::default();
        let mut todo: Vec<ArenaChild> = p.statement_ids().map(ArenaChild::Stmt).collect();
        let mut seen = HashSet::new();
        while let Some(child) = todo.pop() {
            if !seen.insert(child) { continue; }
            match child {
                ArenaChild::Stmt(id) => {
                    match a.stmt_kind(id) {
                        ArenaStmtKind::Const { initializer, .. }
                        | ArenaStmtKind::Let { initializer, .. }
                        | ArenaStmtKind::Var { initializer, .. }
                        | ArenaStmtKind::Assign { value: initializer, .. }
                        | ArenaStmtKind::Guard { initializer, .. }
                        | ArenaStmtKind::Return(Some(initializer))
                        | ArenaStmtKind::Yield(initializer)
                        | ArenaStmtKind::Defer(initializer, _) => sites.value(a, source, initializer),
                        ArenaStmtKind::Command(cmd) => {
                            match &a.command_stmt(cmd).command {
                                ArenaCommand::Run(run) => sites.run(a, source, *run),
                                ArenaCommand::Core { args, .. } => {
                                    for arg in a.command_args(*args) { sites.arg(a, source, arg, "core-argument"); }
                                }
                                ArenaCommand::Proc { args, .. } => {
                                    for arg in a.command_args(*args) { sites.arg(a, source, arg, "proc-command-argument"); }
                                }
                            }
                        }
                        ArenaStmtKind::YieldDelegate(expr) => {
                            let span = a.stmt_span(id);
                            let value = a.expr_span(expr);
                            let prefix = source.get(span.start()..value.start());
                            if let Some(at) = prefix.and_then(|s| s.rfind('@')) {
                                sites.insert(source, Span::new(span.source_id, span.start() + at, value.end()), "yield", "expr");
                            } else {
                                sites.malformed.insert(format!("yield delegate missing @ {:?}", span));
                            }
                        }
                        _ => {}
                    }
                    a.for_each_stmt_child(id, SugarView::Source, |s| todo.push(s));
                }
                ArenaChild::Expr(id) => {
                    match a.expr(id).kind {
                        ArenaExprKind::Run(run) => sites.run(a, source, run),
                        ArenaExprKind::Spawn(form) => {
                            if let ArenaSpawnTarget::Run(run) = form.target { sites.run(a, source, run); }
                        }
                        ArenaExprKind::List(range) => {
                            for item in a.list_elements(range) {
                                if let Some(span) = item.splice_span { sites.insert(source, a.span(span), "list", "expr"); }
                            }
                        }
                        ArenaExprKind::Call { args, .. } => {
                            for arg in a.call_args(args) {
                                if let ArenaCallArgKind::Splice { span, .. } = arg.kind {
                                    sites.insert(source, a.span(span), "call", "expr");
                                }
                            }
                        }
                        _ => {}
                    }
                    a.for_each_expr_child(id, |s| todo.push(s));
                }
                ArenaChild::Pattern(id) => a.for_each_pattern_child(id, |s| todo.push(s)),
                ArenaChild::Block(id) => a.for_each_block_child(id, |s| todo.push(s)),
                ArenaChild::BindingTarget(id) => a.for_each_binding_target_child(id, |s| todo.push(s)),
                ArenaChild::AssignTarget(id) => a.for_each_assign_target_child(id, |s| todo.push(s)),
                ArenaChild::TypeExpr(id) => a.for_each_type_expr_child(id, |s| todo.push(s)),
            }
        }
        if !sites.malformed.is_empty() {
            return Err(sites.malformed.iter().cloned().collect::<Vec<_>>().join(" | "));
        }
        Ok(sites)
    })
}

fn main() -> io::Result<()> {
    for line in io::stdin().lock().lines() {
        let file = line?;
        if file.is_empty() { continue; }
        let source = match std::fs::read_to_string(&file) {
            Ok(s) => s,
            Err(e) => { println!("error\t{file}\tread\t{e:?}"); continue; }
        };
        match inspect(&source) {
            Ok(sites) => {
                println!("file\t{file}\t{}\t{}", sites.rows.len(), sites.runs.len());
                for ((start, end, role, kind), text) in sites.rows {
                    let line = source.as_bytes()[..start].iter().filter(|&&b| b == b'\n').count() + 1;
                    println!("site\t{file}\t{start}\t{end}\t{line}\t{role}\t{kind}\t{text:?}");
                }
            }
            Err(e) => println!("error\t{file}\tparse-or-span\t{e:?}"),
        }
    }
    Ok(())
}

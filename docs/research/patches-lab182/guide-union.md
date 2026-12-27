# Pure XSH closed union addition to the catalog task guide

Use precise nominal custom errors at each leaf; combine their types explicitly:
type PrepareError = Union[LabCatalog, LabRead, LabVerify]
type PipelineError = Union[LabCatalog, LabRead, LabVerify, LabPlan]
pure prepare(catalog: List[Entry], q: Request) -> Result[Entry,PrepareError] { let e=lookup(catalog,q.key)?; ... }
The ? operator propagates only compatible members of the enclosing Result error type. Widen into the larger explicit union at a composing call, not default Error. Stored Result values are ordinary data: pure batch(f,catalog,requests){ [f(catalog,q) for q in requests] }. Use named pure functions, including checked immutable captures. An expected Result literal in a comparison may need a typed binding Result[Decision,PipelineError] so Ok(...) does not default to broad Error.

For exhaustive reporting, match outer Result via Ok(d) and Err(e). Narrow e by type pattern, e.g. c is LabCatalog => match c { LabCatalog.Missing {key} => ...; LabCatalog.Ambiguous {key,count} => ... }. Repeat for each union member. Direct error variant patterns on the written union are not admitted in this published build. Recovering one variant inside a family does not give a variant-subtracted return family type; handle remaining family variants exhaustively when required. No real operation, only supplied immutable fields and returned data/trace.

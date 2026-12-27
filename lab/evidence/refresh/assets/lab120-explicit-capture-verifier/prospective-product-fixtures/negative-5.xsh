error First = Failed
error Second = Failed
error Third = Failed
pure first() -> Result[Int, First] { Err(First.Failed()) }
pure second() -> Result[Int, Second] { Err(Second.Failed()) }
pure third() -> Result[Int, Third] { Err(Third.Failed()) }
pure opened() -> Result[Int, Error] { first() }
proc cleanup() [] -> Result[Unit, Third] { Err(Third.Failed()) }
pure captured() -> Result[Int, Union[First, Second]] { let inferred = try { let _ = first()?; second()? }; let annotated: Result[Int, Union[First, Second]] = inferred; annotated }

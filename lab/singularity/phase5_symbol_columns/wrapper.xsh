
export pure lab66_defined(unit: contract.Object) -> List[Str] { defined_names(unit) }
export pure lab66_rank(symbol: contract.Symbol, live: Bool) -> Int? { rank_of(symbol, live) }

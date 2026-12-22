##! First-executed correctness for one Code Mode trial.

## One attempt's outcome.
export enum Program: Str {
  Correct = "correct",
  Wrong = "wrong",
  Failed = "failed",
  Rejected = "rejected",
  NoAnswer = "no-answer",
  InfraFailure = "infra-error",
  ProviderFailure = "provider-error",
}

## Attempt history in chronological order.
export type Cell = {statuses: List[Program]}

pure ran(status: Program) -> Bool {
  status != Rejected and status != NoAnswer
}

## Whether the first program that ran was correct; a cell that ran none is not.
export pure first_executed(cell: Cell) -> Bool {
  let executed = cell.statuses |> where(ran)
  !executed.is_empty() and executed[0] == .Correct
}

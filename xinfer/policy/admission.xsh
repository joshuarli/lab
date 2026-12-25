##! Pure FIFO admission policy for inference requests.

## Scheduler capacity, request queues, and pending aborts.
export type State = {slots: Int, waiting: List[Str], prefilling: List[Str], running: List[Str], aborting: List[Str]}

## The state after a step and the IDs aborted and admitted, in order.
export type Step = {state: State, aborted: List[Str], admitted: List[Str]}

## The cleared state and failed IDs in running, prefilling, then waiting order.
export type Failure = {state: State, failed: List[Str]}

pure contains_request(state: State, id: Str) -> Bool {
  id in state.waiting or id in state.prefilling or id in state.running
}

pure without(ids: List[Str], id: Str) -> List[Str] {
  [item for item in ids if item != id]
}

## Create an empty scheduler with at least one slot.
export pure start(slots: Int) -> Result[State, Error] {
  return Err(error.failure("slots")) if slots < 1
  Ok(State(slots: slots, waiting: [], prefilling: [], running: [], aborting: []))
}

## Validate a request and append it to the waiting queue without admitting it.
export pure submit(state: State, id: Str, prompt_tokens: Int) -> Result[State, Error] {
  return Err(error.failure("exists")) if contains_request(state, id)
  let depth = state.waiting.len()
  return Err(error.failure("queue-full")) if depth >= 32 and depth >= 4 * state.slots
  return Err(error.failure("empty-prompt")) if prompt_tokens < 1
  Ok(State(
    slots: state.slots,
    waiting: state.waiting.push(id),
    prefilling: state.prefilling,
    running: state.running,
    aborting: state.aborting
  ))
}

## Record an abort once, even if the request has not been submitted yet.
export pure abort(state: State, id: Str) -> State {
  return state if id in state.aborting
  State(
    slots: state.slots,
    waiting: state.waiting,
    prefilling: state.prefilling,
    running: state.running,
    aborting: state.aborting.push(id)
  )
}

## Apply pending aborts in order, then admit a FIFO prefix into available slots.
export pure step(state: State, paused: Bool, over_limit: Bool) -> Step {
  var waiting = state.waiting
  var prefilling = state.prefilling
  var running = state.running
  var aborted: List[Str] = []
  for id in state.aborting {
    if id in waiting or id in prefilling or id in running {
      waiting = without(waiting, id)
      prefilling = without(prefilling, id)
      running = without(running, id)
      aborted += [id]
    }
  }

  let limited = paused or over_limit
  var active = prefilling.len() + running.len()
  var admitted: List[Str] = []
  for id in waiting {
    if active >= state.slots or (limited and active > 0) {
      break
    }
    admitted += [id]
    active += 1
  }

  Step(
    state: State(
      slots: state.slots,
      waiting: waiting[admitted.len()..],
      prefilling: prefilling + admitted,
      running: running,
      aborting: []
    ),
    aborted: aborted,
    admitted: admitted
  )
}

## Move a prefilling request to the end of the running queue.
export pure prefilled(state: State, id: Str) -> Result[State, Error] {
  return Err(error.failure("not-prefilling")) if id not in state.prefilling
  Ok(State(
    slots: state.slots,
    waiting: state.waiting,
    prefilling: without(state.prefilling, id),
    running: state.running.push(id),
    aborting: state.aborting
  ))
}

## Remove a running request.
export pure finish(state: State, id: Str) -> Result[State, Error] {
  return Err(error.failure("not-running")) if id not in state.running
  Ok(State(
    slots: state.slots,
    waiting: state.waiting,
    prefilling: state.prefilling,
    running: without(state.running, id),
    aborting: state.aborting
  ))
}

## Fail all tracked requests without clearing pending aborts.
export pure fail_all(state: State) -> Failure {
  Failure(
    state: State(slots: state.slots, waiting: [], prefilling: [], running: [], aborting: state.aborting),
    failed: state.running + state.prefilling + state.waiting
  )
}

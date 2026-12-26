##! Pure host-memory admission guard: periodic samples set the scheduler's over_limit input.

## Hysteresis guard state. `floor_available` limits admission; `resume_available` clears it.
export type State = {
  floor_available: Int,
  resume_available: Int,
  sample_every: Int,
  ticks: Int,
  samples: Int,
  limited: Bool,
  limited_ticks: Int,
  last_available: Int,
}

## Create a guard sampling every `sample_every` ticks with 25% hysteresis above the floor.
export pure start(floor_bytes: Int, sample_every: Int) -> Result[State, Error] {
  return Err(error.failure("guard-args")) if floor_bytes < 0 or sample_every < 1
  Ok(State(floor_available: floor_bytes, resume_available: floor_bytes + floor_bytes / 4,
    sample_every: sample_every, ticks: 0, samples: 0, limited: false, limited_ticks: 0,
    last_available: -1))
}

## True when the coming tick samples host memory.
export pure due(state: State) -> Bool {
  state.ticks % state.sample_every == 0
}

## Count one tick without a sample.
export pure advance(state: State) -> State {
  let limited = state.limited
  let limited_ticks = if limited { state.limited_ticks + 1 } else { state.limited_ticks }
  State(floor_available: state.floor_available, resume_available: state.resume_available,
    sample_every: state.sample_every, ticks: state.ticks + 1, samples: state.samples,
    limited: limited, limited_ticks: limited_ticks, last_available: state.last_available)
}

## Apply one host-memory observation (bytes available); limit below the floor, clear at the resume mark.
export pure observe(state: State, available: Int) -> Result[State, Error] {
  return Err(error.failure("guard-available")) if available < 0
  var limited = state.limited
  if available < state.floor_available {
    limited = true
  }
  if available >= state.resume_available {
    limited = false
  }
  let limited_ticks = if limited { state.limited_ticks + 1 } else { state.limited_ticks }
  Ok(State(floor_available: state.floor_available, resume_available: state.resume_available,
    sample_every: state.sample_every, ticks: state.ticks + 1, samples: state.samples + 1,
    limited: limited, limited_ticks: limited_ticks, last_available: available))
}

## The over_limit input passed to the scheduler for this tick.
export pure over_limit(state: State) -> Bool {
  state.limited
}

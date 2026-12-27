pure observation_scope_json(value: ObservationScope) -> JsonObservationScope {
  {
    ...value,
    mount_namespace: observation_state_json(value.mount_namespace),
    network_namespace: text_observation_json(value.network_namespace),
    pid_namespace: text_observation_json(value.pid_namespace),
    cgroup_namespace: text_observation_json(value.cgroup_namespace),
    uts_namespace: text_observation_json(value.uts_namespace),
    ipc_namespace: text_observation_json(value.ipc_namespace),
    user_namespace: text_observation_json(value.user_namespace),
    time_namespace: text_observation_json(value.time_namespace),
    visible_cgroup: text_observation_json(value.visible_cgroup),
  }
}

pure observation_scope_xsh(value: JsonObservationScope) -> Result[ObservationScope] {
  {
    ...value,
    mount_namespace: text_observation_xsh(value.mount_namespace)?,
    network_namespace: text_observation_xsh(value.network_namespace)?,
    pid_namespace: text_observation_xsh(value.pid_namespace)?,
    cgroup_namespace: text_observation_xsh(value.cgroup_namespace)?,
    uts_namespace: text_observation_xsh(value.uts_namespace)?,
    ipc_namespace: text_observation_xsh(value.ipc_namespace)?,
    user_namespace: text_observation_xsh(value.user_namespace)?,
    time_namespace: text_observation_xsh(value.time_namespace)?,
    visible_cgroup: text_observation_xsh(value.visible_cgroup)?,
  }
}

pure cgroup_resource_json(value: CgroupResource) -> JsonCgroupResource {
  {
    ...value,
    path: text_observation_json(value.path),
    state: observation_state_json(value.state),
  }
}

pure cgroup_resource_xsh(value: JsonCgroupResource) -> Result[CgroupResource] {
  {
    ...value,
    path: text_observation_xsh(value.path)?,
    state: observation_state_xsh(value.state)?,
  }
}

pure network_address_json(value: NetworkAddress) -> JsonNetworkAddress {
  {
    ...value,
    address: text_observation_json(value.address),
    broadcast: text_observation_json(value.broadcast),
    attributes: network_attributes_json(value.attributes),
  }
}

pure network_address_xsh(value: JsonNetworkAddress) -> Result[NetworkAddress] {
  {
    ...value,
    address: text_observation_xsh(value.address)?,
    broadcast: text_observation_xsh(value.broadcast)?,
    attributes: network_attributes_xsh(value.attributes)?,
  }
}

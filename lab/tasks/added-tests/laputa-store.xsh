##! A bootstrap refuses an accepted generation that no longer verifies, and keeps it.
use trust.store as trust_store

proc stage_system(ctx: TestContext, name: Str) -> Result[Path, Error] {
  let root = test.temp_dir(ctx, name:)?
  let seed = fp"{root}/usr/share/laputa/trust/seed"
  for parent in [seed, fp"{root}/etc/laputa", fp"{root}/etc/ssl/certs"] { parent.mkdir() }
  fp"{seed}/ca-certificates.crt".write(p"packages/ca-certificates/files/cacert.pem".read_bytes()?)
  fp"{seed}/trust-policy".write(p"packages/ca-certificates/files/trust-policy".read_bytes()?)
  fp"{root}/etc/ssl/certs/ca-certificates.crt".symlink(to: p"../../../var/lib/laputa/trust/active/ca-certificates.crt")
  fp"{root}/etc/laputa/trust-policy".symlink(to: p"../../var/lib/laputa/trust/active/trust-policy")
  root
}

test trust_bootstrap_refuses_and_keeps_a_damaged_accepted_generation [fs, error] { |ctx|
  let root = stage_system(ctx, "trust-damaged-accepted")?
  let generation = trust_store.trust_store_bootstrap_from_seeds(root)?
  let paths = trust_store.trust_store_paths(root)
  assert trust_store.trust_store_read_accepted(paths)? == generation
  let bundle = fp"{trust_store.trust_store_generation_dir(paths, generation)}/{trust_store.TRUST_BUNDLE_NAME}"
  bundle.write("damaged\n")
  paths.active.remove()

  assert trust_store.trust_store_bootstrap_from_seeds(root) is Err(_)
  assert bundle.read_text()? == "damaged\n"
}

pure compose(left, right) { {...left, ...right} }
pure forward(first, second) { compose(first, second) }
pure source_row(revision, tag, url) { {source_revision: revision, release_tag: tag, archive_url: url, state: "staged-only"} }
pure artifact_row(size, sha, lock_sha) { {archive_bytes: size, archive_sha256: sha, library_lock_sha256: lock_sha} }
pure stage_row(revision, tag, url, size, sha, lock_sha) { forward(source_row(revision, tag, url), artifact_row(size, sha, lock_sha)) }
pure qualify_row(revision, sha, lock_sha) { {qualified_revision: revision, qualified_archive_sha256: sha, qualified_lock_sha256: lock_sha, qualified: true} }
pure attach(staged, evidence) { forward(staged, evidence) }
pure manifest_row(product, version, target, revision, lock_sha) { {schema_version: 1, product: product, version: version, target: target, source_revision: revision, sources_lock_sha256: lock_sha} }
pure manifest(product, version, target, revision, lock_sha, extra) { compose(manifest_row(product, version, target, revision, lock_sha), extra) }
pure stage_observer(row) { {revision: row.source_revision, size: row.archive_bytes, checksum: row.archive_sha256, state: row.state} }
pure known_order() { {...{a: 1, b: "before"}, ...{a: "after", c: true}} }
pure known_disjoint() { {...{a: 1}, ...{b: 2}} }
pure one_leading(row) { {...row, state: "staged-only"} }

# Stronger one-leading-row incumbent, reusing existing relational overrides.
pure stage(source, artifact) { {...source, archive_bytes: artifact.archive_bytes, archive_sha256: artifact.archive_sha256, library_lock_sha256: artifact.library_lock_sha256} }
pure attach(staged, evidence) { {...staged, qualified_revision: evidence.qualified_revision, qualified_archive_sha256: evidence.qualified_archive_sha256, qualified_lock_sha256: evidence.qualified_lock_sha256, qualified: evidence.qualified} }
type Source = {source_revision: Str, release_tag: Str, archive_url: Str, state: Str}
type Artifact = {archive_bytes: Int, archive_sha256: Str, library_lock_sha256: Str}
type Qualification = {qualified_revision: Str, qualified_archive_sha256: Str, qualified_lock_sha256: Str, qualified: Bool}
type Case = {source: Source, artifact: Artifact, qualification: Qualification}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let staged = stage(case.source, case.artifact)
  let combined = attach(staged, case.qualification)
  print json.encode({staged: staged, combined: combined})?
}

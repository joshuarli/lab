# Explicit typed source and archive input records plus explicit result construction.
type Source = {source_revision: Str, release_tag: Str, archive_url: Str, state: Str}
type Artifact = {archive_bytes: Int, archive_sha256: Str, library_lock_sha256: Str}
type Staged = {source_revision: Str, release_tag: Str, archive_url: Str, state: Str, archive_bytes: Int, archive_sha256: Str, library_lock_sha256: Str}
type Qualification = {qualified_revision: Str, qualified_archive_sha256: Str, qualified_lock_sha256: Str, qualified: Bool}
type Combined = {source_revision: Str, release_tag: Str, archive_url: Str, state: Str, archive_bytes: Int, archive_sha256: Str, library_lock_sha256: Str, qualified_revision: Str, qualified_archive_sha256: Str, qualified_lock_sha256: Str, qualified: Bool}
pure stage(source: Source, artifact: Artifact) -> Staged {
  Staged(source_revision: source.source_revision, release_tag: source.release_tag, archive_url: source.archive_url, state: source.state,
    archive_bytes: artifact.archive_bytes, archive_sha256: artifact.archive_sha256, library_lock_sha256: artifact.library_lock_sha256)
}
pure attach(staged: Staged, evidence: Qualification) -> Combined {
  Combined(source_revision: staged.source_revision, release_tag: staged.release_tag, archive_url: staged.archive_url, state: staged.state,
    archive_bytes: staged.archive_bytes, archive_sha256: staged.archive_sha256, library_lock_sha256: staged.library_lock_sha256,
    qualified_revision: evidence.qualified_revision, qualified_archive_sha256: evidence.qualified_archive_sha256,
    qualified_lock_sha256: evidence.qualified_lock_sha256, qualified: evidence.qualified)
}
type Case = {source: Source, artifact: Artifact, qualification: Qualification}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let staged = stage(case.source, case.artifact)
  let combined = attach(staged, case.qualification)
  print json.encode({staged: staged, combined: combined})?
}

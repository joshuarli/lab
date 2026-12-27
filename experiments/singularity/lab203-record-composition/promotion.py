#!/usr/bin/env python3
"""Pure bounded qualification predicate. Trusted observations are supplied
separately by the owned fixture verifier and CI decision observer. This is
not an opaque type, signature, origin authentication protocol, or deployer.
No fields or row shape alone provide authority; no external actions.
"""
import hashlib

def sha(data):return hashlib.sha256(data).hexdigest()

def eligible(row, archive, lock, expected_revision, checked_artifact, ci):
    if checked_artifact is None:return False,'no-independent-artifact-check'
    if ci is None:return False,'no-independent-ci-check'
    if type(ci) is not dict or ci.get('eligible') is not True or ci.get('revision')!=expected_revision:return False,'ci-mismatch'
    needed={'source_revision':str,'release_tag':str,'archive_url':str,'state':str,'archive_bytes':int,'archive_sha256':str,'library_lock_sha256':str,'qualified_revision':str,'qualified_archive_sha256':str,'qualified_lock_sha256':str,'qualified':bool}
    if type(row) is not dict or any(type(row.get(k)) is not t for k,t in needed.items()):return False,'missing-or-bad-qualified-shape'
    if row['qualified'] is not True or row['state']!='staged-only':return False,'not-staged-qualified'
    actual={'source_revision':expected_revision,'archive_bytes':len(archive),'archive_sha256':sha(archive),'library_lock_sha256':sha(lock)}
    if type(checked_artifact) is not dict or set(checked_artifact)!=set(actual) or any(type(checked_artifact[k]) is not type(v) or checked_artifact[k]!=v for k,v in actual.items()):return False,'artifact-observer-mismatch'
    if any(row[k]!=v for k,v in actual.items()):return False,'staged-fields-mismatch'
    tag='release-'+expected_revision
    if row['release_tag']!=tag or row['archive_url']!='https://github.com/laputa-systems/buildlib/releases/download/'+tag+'/buildlib-xsh.zip':return False,'staged-location-mismatch'
    if (row['qualified_revision'],row['qualified_archive_sha256'],row['qualified_lock_sha256'])!=(expected_revision,actual['archive_sha256'],actual['library_lock_sha256']):return False,'receipt-binding-mismatch'
    return True,'exact-owned-local-witness'

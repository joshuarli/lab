"""Derive public-safe typed commitments from local (not published) actual envelopes."""
import json,hashlib,pathlib,base64,sys
p=pathlib.Path(sys.argv[1])
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
b=(p/'result.json').read_bytes();assert sha(b)=='a194250eaef72e3b07def3f01039afcd87c817197d63ae42fc0e9451d62be020';r=json.loads(b)
for case,row in r['cases'].items():
 out={'format':'LAB80-PORTABLE-COMMITMENT/1','actual_raw_local_only':True,'activation':False,'directions':{}}
 for x,direction in [('A_to_B','A-to-B'),('B_to_A','B-to-A')]:
  f=p/(case+'-'+direction+'.semantic.json');b=f.read_bytes();m=json.loads(b);assert sha(canon(m))==row[x]['semantic_sha']
  def commit(raw):return {'sha256':sha(raw),'byte_length':len(raw)}
  fields=[{k:v for k,v in q.items() if k!='projected_bytes'}|{'projected_bytes_commitment':commit(base64.b64decode(q['projected_bytes'],validate=True))} for q in m['typed_inline_fields']]
  changed=[q for q in m['string_partition_map'] if any(j!=q['source_index'] for j in q['destination_indices']) or len(q['destination_indices'])>1]
  assert len(changed)==row[x]['string_rows_with_changed_or_split_ordinal']
  xs=[base64.b64decode(v,validate=True) for v in m['string_domain']]
  out['directions'][direction]={'actual_local_file_sha':sha(b),'actual_local_file_bytes':len(b),'actual_semantic_json_sha':row[x]['semantic_sha'],
      'source_slots_commitment':sha(canon(m['source_slots'])),'actual_logical_plan_sha':sha(canon(m['root_independent_logical_plan'])),
      'name_dictionary_commitment':sha(canon([commit(v.encode()) for v in m['canonical_name_dictionary']])),
      'name_index_map_sha':sha(canon(m['name_ordinal_map'])),'name_index_map_identity':m['name_ordinal_map']==list(range(len(m['name_ordinal_map']))),
      'complete_projected_String_domain_commitment':sha(canon(sorted([commit(v) for v in xs],key=canon))),
      'string_partition_map_sha':sha(canon(m['string_partition_map'])),'changed_string_partition_rows':changed,
      'inline_fields':fields,'opaque_byte_domain_commitment':sha(canon(m['opaque_byte_domain_committed']))}
 (p/(case+'-commitments.json')).write_bytes(canon(out)+b'\n')
 print(case,sha((p/(case+'-commitments.json')).read_bytes()))

"""Resolve explicit case fields against a freshly verified local export."""
import argparse, json
from pathlib import Path
from export_artwork import sha

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

parser = argparse.ArgumentParser()
parser.add_argument("case",type=Path)
parser.add_argument("out",type=Path)
parser.add_argument("mapping",type=Path)
parser.add_argument("--reviewed",action="store_true")
args = parser.parse_args()
case = read(args.case)
contract = case["output_contract"]
schema = contract.get("schema",contract)
report = (args.out/"preflight.json").resolve()
audit = read(report)
figure = report.parent/Path(audit["file"]).name
if sha(figure)!=audit["file_sha256"] or not audit["checks"]:
    raise ValueError("Missing checks or altered file")
passed = all(item["pass"] is True for item in audit["checks"].values())
if passed != audit["all_pass"]:
    raise ValueError("Inconsistent preflight")
values = {"$figure":str(figure),"$report":str(report),"$case_id":case.get("case_id",case.get("id")),
          "$format":audit["format"],"$status":"ok" if passed and args.reviewed else "partial"}
mapping = read(args.mapping)
for marker in ("$figure","$report","$case_id","$status"):
    if marker not in mapping.values():
        raise ValueError("Missing "+marker)
result = {k:values.get(v,v) if isinstance(v,str) else v for k,v in mapping.items()}
props = schema.get("properties",{})
required = schema.get("required", [] if "properties" in schema else list(schema))
if set(required)-result.keys() or result.get("case_id")!=values["$case_id"] or result.get("status")!=values["$status"]:
    raise ValueError("Missing fields or inconsistent identity/status")
if schema.get("additionalProperties") is False and result.keys()-props.keys():
    raise ValueError("Unexpected fields")
types = {"string": (str,), "number": (float, int), "boolean": (bool,),
         "integer": (int,), "array": (list,), "object": (dict,), "null": (type(None),)}
for key, value in result.items():
    spec = props.get(key, schema.get("additionalProperties", True))
    if spec is True:
        continue
    if spec is False:
        raise ValueError(key)
    if "type" in spec:
        kind = spec["type"]
        choices = kind if isinstance(kind, list) else [kind]
        if not choices or any(not isinstance(t, str) or t not in types for t in choices):
            raise ValueError("Invalid schema type for " + key)
        # Exact types keep JSON booleans distinct from Python integers.
        if not any(type(value) in types[t] for t in choices):
            raise ValueError(key)
    if "enum" in spec and not any(value == option and isinstance(value, bool) == isinstance(option, bool)
                                  for option in spec["enum"]):
        raise ValueError(key)
(args.out/"result.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n", encoding="utf8")

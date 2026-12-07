"""Use the existing SS2 compatibility worker on immutable gold or grounded learned semantics."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

from app.ai import local_semantic_wire as wire
from app.ai.adapter4_route import run_typed_fact_next_v2_route
from verify_ss1_ss2_cross_compatibility import _SS2_WORKER_CODE

from prepare_learning import read_lines


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--learning",type=Path,required=True)
    p.add_argument("--ss2",type=Path,required=True)
    p.add_argument("--subject",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--learned",type=Path)
    p.add_argument("--curved-labels",type=Path)
    args=p.parse_args()
    args.output.mkdir()
    os.environ.update(ALLOW_LIVE_AI="0",AXO_DYNAMIC_CONSTRUCTION_MODE="off",AXO_CONSTRUCTION_EXECUTION="inline")
    argv=["git","-C",str(args.ss2)]
    job=subprocess.check_output([*argv,"rev-parse",f"{args.subject}^{{commit}}"],text=True).strip()
    archive=subprocess.check_output([*argv,"archive","--format=tar",job,"backend/app","backend/cache_identity.lock.json"])
    snap=args.output/"subject"
    snap.mkdir()
    with tarfile.open(fileobj=BytesIO(archive),mode="r:") as f:
        f.extractall(path=snap,filter="data")
    items=[]
    if args.learned:
        parsed=json.loads(args.learned.read_text(encoding="utf-8"))["rows"]
        for row in parsed:
            if payload:=row.get("grounded_payload"):
                items.append((row["case_id"],payload["problem_text"],payload,"learned_native_grounded"))
    else:
        groups=set()
        labels = [args.learning/f"{split}.jsonl" for split in ("train","validation","holdout")]
        if args.curved_labels:
            labels.append(args.curved_labels)
        for path in labels:
            for row in read_lines(path):
                if row["group"] in groups or row["expected_status"]!="SERVED":
                    continue
                groups.add(row["group"])
                raw=json.dumps(row["encoded"],ensure_ascii=False,separators=(",",":"))
                items.append((row["case_id"],row["text"],wire.lower(row["text"],raw),row["group"]))
    request=[]
    local={}
    for cid,text,payload,group in items:
        result=run_typed_fact_next_v2_route(payload)
        scene=(result.scene3d or {}).get("objects") or []
        local[cid]={"status":result.status,"code":result.code,"answers":result.answers,"group":group,
                    "objects_sha256":sha256(json.dumps(scene,sort_keys=True,ensure_ascii=False).encode()).hexdigest() if scene else None}
        request.append({"case_id":cid,"problem_text":text,"ss1_payload":payload})
    inp=args.output/"request.json"
    inp.write_text(json.dumps({"engines":["optimized"],"items":request},ensure_ascii=False),encoding="utf-8")
    be=snap/"backend"
    env={**os.environ,"PYTHONPATH":str(be),"PYTHONDONTWRITEBYTECODE":"1"}
    done=subprocess.run([sys.executable,"-c",_SS2_WORKER_CODE,str(be),str(inp)],env=env,capture_output=True,
                        text=True,encoding="utf-8",check=True,timeout=240)
    report=json.loads([line for line in done.stdout.splitlines() if line.startswith("{")][-1])
    rows=report["results"]["optimized"]
    for row in rows:
        original=local[row["case_id"]]
        row["ss1"]=original
        row["same_kernel_answers"]=row["ss2_kernel_status"]=="SERVED" and row["ss2_answers"]==original["answers"]
        row["same_scene_objects"]=bool(row["scene_objects_sha256"] and row["scene_objects_sha256"]==original["objects_sha256"])
    counts={
        "tested":len(rows),"served":sum(row["ss2_kernel_status"]=="SERVED" for row in rows),
        "answers_agree":sum(row["same_kernel_answers"] for row in rows),
        "dc_equivalent":sum(row["dc_status"]=="ATTACHED" and row["dc_answer_agreement"]=="EQUIVALENT" for row in rows),
        "same_scene_objects":sum(row["same_scene_objects"] for row in rows),
        "scene_continuity":sum(row["formation_continuity_issue_codes"]==[] for row in rows),
    }
    doc={"ss2_commit":job,"backend_archive_sha256":sha256(archive).hexdigest(),
         "scope":"NATIVE_LEARNED_GROUNDED" if args.learned else "VERIFIED_GOLD_ROUND_TRIPS",
         "ss2_meta":report["meta"],"counts":counts,"rows":rows,"L6":"NOT_MEASURED"}
    (args.output/"compatibility.json").write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(counts)


if __name__=="__main__":
    main()

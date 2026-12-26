#!/usr/bin/env python3
"""EVIDENCE TESTS — prove the Invocation Default stamps UNREAD and
Instrument-Change Expiry bites, without ever rewriting the chained
log. Fixtures ride programs present in both homes (chainlog.py, magnet.py) as the
resolving instruments; scratch logs/registries live in temp dirs.
Run: python3 evidence_test.py — exit 0 only if every check passes.
"""
import hashlib, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chainlog, evidence

failures = []


def check(label, condition, detail):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {detail}")
    if not condition:
        failures.append(label)


def paths(directory):
    return (os.path.join(directory, "decisions.jsonl"),
            os.path.join(directory, "instruments.json"))


def status_of(statuses, wanted):
    for row in statuses:
        if row["id"] == wanted:
            return row
    return None


def file_digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def main():
    with tempfile.TemporaryDirectory() as directory:
        log_path, registry_path = paths(directory)
        evidence.register_instrument("chainlog", "1",
                                     registry_path=registry_path)
        evidence.register_instrument("magnet", "1",
                                     registry_path=registry_path)

        bare = evidence.record_decision("ship the cover set", None,
                                        log_path, registry_path)
        check("no instrument stamps UNREAD at write time",
              bare["stamped"] == "UNREAD", f"stamped={bare['stamped']}")
        statuses = evidence.compute_statuses(log_path, registry_path)
        row = status_of(statuses, bare["id"])
        check("no-instrument decision audits as UNREAD",
              row["status"] == "UNREAD", row["detail"])

        fake = evidence.record_decision("trust the phantom checker",
                                        "nosuchchecker", log_path,
                                        registry_path)
        statuses = evidence.compute_statuses(log_path, registry_path)
        row = status_of(statuses, fake["id"])
        check("fake instrument name reads UNREAD",
              fake["stamped"] == "UNREAD" and row["status"] == "UNREAD",
              row["detail"])

        judge_call = evidence.record_decision("judge cover A", "chainlog",
                                            log_path, registry_path)
        magnet_call = evidence.record_decision("match pattern B", "magnet",
                                               log_path, registry_path)
        statuses = evidence.compute_statuses(log_path, registry_path)
        check("real instruments read READ",
              status_of(statuses, judge_call["id"])["status"] == "READ"
              and status_of(statuses, magnet_call["id"])["status"] == "READ",
              "chainlog + magnet both READ at version 1")

        digest_before = file_digest(log_path)
        evidence.register_instrument("chainlog", "2",
                                     registry_path=registry_path)
        statuses = evidence.compute_statuses(log_path, registry_path)
        judge_row = status_of(statuses, judge_call["id"])
        magnet_row = status_of(statuses, magnet_call["id"])
        check("version bump expires that instrument's decisions only",
              judge_row["status"] == "EXPIRED"
              and magnet_row["status"] == "READ",
              f"chainlog: {judge_row['detail']}; magnet: {magnet_row['status']}")
        check("expiry names the instrument and version change",
              "chainlog" in judge_row["detail"] and "1 -> 2" in judge_row["detail"],
              judge_row["detail"])
        check("chained log unrewritten by expiry (hash check)",
              file_digest(log_path) == digest_before,
              "log bytes identical before and after the bump")
        intact, message = chainlog.verify_chain(log_path)
        check("chain still verifies after expiry", intact, message)

        evidence.record_reread(judge_call["id"], "chainlog", log_path,
                               registry_path)
        statuses = evidence.compute_statuses(log_path, registry_path)
        row = status_of(statuses, judge_call["id"])
        check("reread under the new version restores READ",
              row["status"] == "READ" and row["version"] == "2",
              row["detail"])
        intact, message = chainlog.verify_chain(log_path)
        check("chain still verifies after reread", intact, message)

        counts = {"READ": 0, "UNREAD": 0, "EXPIRED": 0}
        for row in statuses:
            counts[row["status"]] += 1
        check("status counts cover every decision",
              sum(counts.values()) == 4
              and counts["UNREAD"] == 2 and counts["READ"] == 2,
              json.dumps(counts, sort_keys=True))

    total = 11
    print(f"evidence: {total - len(failures)}/{total} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

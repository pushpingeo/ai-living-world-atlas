"""The sweep records only what it saw (24 Dec 2026; docs/spikes/sweep-false-failures-2026-12-24.md).

A service we didn't ask keeps its last result. Silence counts when heard twice. A dead host retires whole, and nothing
retires on silence alone until a look from another network has failed too.

Run: python -m pytest tests
"""
import asyncio
import time
from datetime import date, timedelta
from types import SimpleNamespace

import pandas as pd

from atlas import elsewhere, sweep

POP_COLS = ["uid", "dataset_id", "service_url", "protocol", "match_key", "orig_title", "orig_abstract"]
D1, D2, D3 = date(2026, 12, 22), date(2026, 12, 23), date(2026, 12, 24)
SILENT = ("fail", "TimeoutError: ", [], True, None)
REFUSED = ("fail", "HTTP 403", [], False, None)
NOT_ASKED = (sweep.NOT_ASKED, "not asked: host silent after 10 services in a row (TimeoutError: )", [], False, None)


def svc(host, i):
    return f"https://{host}/arcgis/rest/services/S{i}/MapServer"


def world(host="big.example", n=30, status="ok", last="2026-12-15", curated=()):
    """n endpoints, one per service, all on one host, each last seen `status` on `last`."""
    pop, st = [], []
    for i in range(n):
        uid, s = f"{host}-{i}", svc(host, i)
        pop.append((uid, f"d{i}", s, "arcgis-mapserver", f"url:{s}/0" if i in curated else uid, "t", "a"))
        row = dict.fromkeys(sweep.STATE_COLS)
        row.update(uid=uid, dataset_id=f"d{i}", service_url=s, protocol="arcgis-mapserver", status=status,
                   last_checked=last, last_ok=last if status == "ok" else None, fails_in_row=0, retired=False)
        st.append(row)
    return pd.DataFrame(pop, columns=POP_COLS), pd.DataFrame(st, columns=sweep.STATE_COLS)


def ok(pop, i):
    s = pop.loc[i, "service_url"]
    layer = SimpleNamespace(uid=pop.loc[i, "uid"], layer_url=s + "/0", title="t", abstract="a")
    return ("ok", "1 layers", [layer], False, None)


def night(pop, asked, result, rest=NOT_ASKED):
    """The first `asked` services got `result`; we had stopped asking by the others."""
    return {(s, p): (result if i < asked else rest) for i, (s, p) in enumerate(zip(pop["service_url"], pop["protocol"]))}


def rate(st):
    live = st[~st["retired"].astype(bool)]
    return live["status"].isin(sweep.RESOLVING).mean()


# --- what counts as silence

def test_silence_is_no_answer_at_all_and_an_error_document_is_an_answer():
    for e in ("TimeoutError: ", "ClientConnectorError: Cannot connect to host x", "ClientOSError: [Errno 104] Connection reset by peer",
              "ServerDisconnectedError: Server disconnected", "ClientConnectorDNSError: Cannot connect to host x"):
        assert sweep.silence(e), e
    for e in ("HTTP 404", "HTTP 503", "not json", "parse: ParseError: junk", "{'code': 499, 'message': 'Token Required'}",
              "ClientConnectorCertificateError: Cannot connect to host x", "robots.txt disallows", ""):
        assert not sweep.silence(e), e
    assert sweep.refusal("HTTP 403") and sweep.refusal("HTTP 429") and sweep.refusal("HTTP 503")
    assert not sweep.refusal("HTTP 404") and not sweep.refusal("TimeoutError: ")


# --- 22 Dec in miniature: a healthy host silent to one night's runner

def test_one_silent_night_changes_no_result_and_everything_is_asked_again_the_next_night():
    pop, st = world(n=30)
    st1, outcomes, _, down, r = sweep.apply(pop, st, night(pop, 10, SILENT), D1)
    assert (st1["status"] == "ok").all() and rate(st1) == 1.0          # nothing recorded as failed
    assert (st1["last_checked"] == "2026-12-15").all()                  # the last real check stands
    assert (st1["fails_in_row"] == 0).all() and st1["first_fail"].isna().all()
    assert outcomes == [] and "big.example" in down
    assert r["not_asked"] == 20 and r["to_confirm"] == 10
    assert (st1["last_tried"] == "2026-12-22").all()
    assert st1["silent_since"].notna().sum() == 10
    assert st1.loc[10, "tried_note"].startswith("not asked: host silent")
    # all 30 services are due the next night, though they were "checked" a week ago at most
    due = sweep.due_services(pop, st1, D2, 45000, seed=7)
    assert len(due) == 30
    # the next night's runner gets answers: no trace is left
    res = {(s, p): ok(pop, i) for i, (s, p) in enumerate(zip(pop["service_url"], pop["protocol"]))}
    st2 = sweep.apply(pop, st1, res, D2)[0]
    assert (st2["status"] == "ok").all() and st2["silent_since"].isna().all() and st2["tried_note"].isna().all()
    assert st2["host_silent_since"].isna().all() and (st2["host_silent_nights"] == 0).all()


def test_under_the_old_rule_the_same_night_failed_all_thirty():
    """What this replaced: 'host unreachable' was written as a failure for services never asked."""
    pop, st = world(n=30)
    old = {k: (("fail", "host unreachable (stopped after repeated network failures)", [], None, None) if v[0] == sweep.NOT_ASKED else
               ("fail", "TimeoutError: ", [], None, None)) for k, v in night(pop, 10, SILENT).items()}
    assert rate(sweep.apply(pop, st, old, D1)[0]) == 0.0


# --- silence heard twice

def test_a_second_silence_counts_from_the_first_and_as_two_checks():
    pop, st = world(host="small.example", n=3)
    st1 = sweep.apply(pop, st, night(pop, 3, SILENT), D1)[0]
    assert (st1["status"] == "ok").all()
    st2, outcomes, *_ = sweep.apply(pop, st1, night(pop, 3, SILENT), D2)
    assert (st2["status"] == "fail").all() and (st2["first_fail"] == "2026-12-22").all()
    assert (st2["fails_in_row"] == 2).all() and st2["silent_since"].isna().all()
    assert (st2["last_checked"] == "2026-12-23").all() and len(outcomes) == 3


def test_an_error_the_service_sends_counts_at_once():
    pop, st = world(host="small.example", n=3)
    for res in (REFUSED, ("fail", "HTTP 404", [], False, None), ("fail", "{'code': 499, 'message': 'Token Required'}", [], False, None)):
        out = sweep.apply(pop, st, night(pop, 3, res), D1)[0]
        assert (out["status"] == "fail").all() and (out["fails_in_row"] == 1).all() and out["silent_since"].isna().all()


def test_a_curated_endpoint_is_never_held():
    pop, st = world(host="small.example", n=2, curated={0})
    out = sweep.apply(pop, st, night(pop, 2, SILENT), D1)[0].set_index("uid")
    assert out.loc["small.example-0", "status"] == "fail" and out.loc["small.example-1", "status"] == "ok"


def test_an_endpoint_already_failing_is_not_held():
    pop, st = world(host="small.example", n=1, status="fail")
    st.loc[0, ["fails_in_row", "first_fail"]] = [1, "2026-12-15"]
    out = sweep.apply(pop, st, night(pop, 1, SILENT), D1)[0]
    assert out.loc[0, "fails_in_row"] == 2 and out.loc[0, "last_checked"] == "2026-12-22"


# --- a dead host

def test_from_the_second_silent_night_unasked_services_read_host_down_on_the_hosts_evidence():
    pop, st = world(n=30)
    st1 = sweep.apply(pop, st, night(pop, 10, SILENT), D1)[0]
    st2 = sweep.apply(pop, st1, night(pop, 10, SILENT), D2)[0]
    assert (st2["host_silent_since"] == "2026-12-22").all() and (st2["host_silent_nights"] == 2).all()
    assert (st2["status"] == "host-down").all()                # asked twice and silent, or unasked on a silent host
    assert st2.loc[29, "detail"] == "host silent since 2026-12-22: not asked tonight"
    assert st2.loc[29, "last_checked"] == "2026-12-15"         # ...and still honest about when it was last seen
    assert (st2["first_fail"] == "2026-12-22").all()
    # a dead host keeps the 3-day rhythm: nothing on it is due the night after
    assert sweep.due_services(pop, st2, D3, 45000, seed=7) == []
    assert len(sweep.due_services(pop, st2, D2 + timedelta(days=3), 45000, seed=7)) == 30


def test_a_dead_host_retires_whole_after_three_nights_over_thirty_days_if_the_second_look_agrees():
    pop, st = world(n=30)
    days = [date(2026, 11, 20) + timedelta(days=3 * i) for i in range(11)]   # 20 Nov ... 20 Dec
    for d in days[:-1]:
        st, _, _, _, r = sweep.apply(pop, st, night(pop, 10, SILENT), d)
        assert not st["retired"].any() and r["due"] == 0
    last = days[-1]
    # no second look: every endpoint has met the rule, and all of them wait
    out, _, _, _, r = sweep.apply(pop, st, night(pop, 10, SILENT), last)
    assert not out["retired"].any() and r["waiting"] == 30 and r["waiting_hosts"] == ["big.example"] and r["due"] == 0
    # the second look answers: the host is alive for everyone but us, and nothing retires
    out, _, _, _, r = sweep.apply(pop, st, night(pop, 10, SILENT), last, elsewhere={"big.example": True})
    assert not out["retired"].any() and r["alive_elsewhere"] == ["big.example"] and r["waiting"] == 0
    assert out["tried_note"].str.startswith("answers from another network").all()
    # the second look fails too: the host goes, the services we asked and the ones we didn't
    out, _, _, _, r = sweep.apply(pop, st, night(pop, 10, SILENT), last, elsewhere={"big.example": False})
    assert out["retired"].all() and r["due"] == 30 and (out["status"] == "host-down").all()
    assert "nothing on it answered" in out.loc[29, "detail"] or out.loc[29, "status"] == "host-down"


def test_one_answer_clears_what_we_remember_of_a_host():
    pop, st = world(n=30)
    st = sweep.apply(pop, st, night(pop, 10, SILENT), D1)[0]
    st = sweep.apply(pop, st, night(pop, 10, SILENT), D2)[0]
    res = night(pop, 10, SILENT)
    res[(pop.loc[0, "service_url"], "arcgis-mapserver")] = ok(pop, 0)
    out = sweep.apply(pop, st, res, D3)[0]
    assert out["host_silent_since"].isna().all() and (out["host_silent_nights"] == 0).all()
    assert out.loc[0, "status"] == "ok"


def test_a_host_we_gave_up_on_is_on_the_thirty_day_rule_however_few_we_asked():
    pop, st = world(n=15, status="fail", last="2026-12-19")
    st["fails_in_row"], st["first_fail"] = 2, "2026-12-05"       # 17 days: past the 14-day rule, short of the 30
    out, _, _, down, r = sweep.apply(pop, st, night(pop, 10, SILENT), D1, elsewhere={"big.example": False})
    assert "big.example" in down and not out["retired"].any() and r["due"] == 0
    assert (out.loc[:9, "status"] == "host-down").all()


def test_retiring_on_an_error_answer_needs_no_second_look():
    pop, st = world(host="small.example", n=2, status="fail", last="2026-12-19")
    st["fails_in_row"], st["first_fail"] = 2, "2026-12-05"
    out, _, _, _, r = sweep.apply(pop, st, night(pop, 2, ("fail", "HTTP 404", [], False, None)), D1)
    assert out["retired"].all() and r["due"] == 2 and r["waiting"] == 0


def test_retiring_on_a_refusal_waits_for_the_second_look_too():
    pop, st = world(host="small.example", n=2, status="fail", last="2026-12-19")
    st["fails_in_row"], st["first_fail"] = 2, "2026-12-05"
    out, _, _, _, r = sweep.apply(pop, st, night(pop, 2, REFUSED), D1)
    assert not out["retired"].any() and r["waiting"] == 2
    assert sweep.apply(pop, st, night(pop, 2, REFUSED), D1, elsewhere={"small.example": False})[0]["retired"].all()


def test_retiring_on_silence_waits_for_the_second_look():
    pop, st = world(host="small.example", n=2, status="fail", last="2026-12-19")
    st["fails_in_row"], st["first_fail"] = 2, "2026-12-05"
    out, _, _, _, r = sweep.apply(pop, st, night(pop, 2, SILENT), D1)
    assert not out["retired"].any() and r["waiting"] == 2 and (out["fails_in_row"] == 3).all()
    out, _, _, _, r = sweep.apply(pop, st, night(pop, 2, SILENT), D1, elsewhere={"small.example": False})
    assert out["retired"].all() and r["waiting"] == 0


def test_the_report_and_history_say_what_was_not_seen():
    pop, st = world(n=30)
    res = night(pop, 10, SILENT)
    out, outcomes, _, down, r = sweep.apply(pop, st, res, D1)
    md, h = sweep.report(out, outcomes, res, down, 0, "", D1, 60, {"requests": 10}, 30, r)
    assert "Not asked tonight: 20 services (20 endpoints) on 1 hosts" in md
    assert "No answer, held to confirm: 10 endpoints (10 new tonight)" in md
    assert h["services_not_asked"] == 20 and h["to_confirm"] == 10 and h["resolving_rate"] == 1.0


# --- the checking loop

def run(services, check, always=frozenset(), seconds=30):
    pauses = []

    async def sleep(s):
        pauses.append(s)

    res, stats = asyncio.run(sweep.run_checks(services, time.monotonic() + seconds, 0, data_checks=False, always=always,
                                              check=check, sleep=sleep))
    return res, stats, pauses


def test_after_ten_silences_in_a_row_the_rest_of_the_host_is_not_asked_not_failed():
    services = [(svc("dead.example", i), "arcgis-mapserver") for i in range(40)] + [(svc("fine.example", i), "arcgis-mapserver") for i in range(5)]
    asked = []

    async def check(c, s, p):
        asked.append(s)
        return ("fail", "TimeoutError: ", [], True) if "dead.example" in s else ("ok", "0 layers", [], False)

    res, stats, pauses = run(services, check)
    dead = [v for k, v in res.items() if "dead.example" in k[0]]
    assert sum(v[0] == sweep.NOT_ASKED for v in dead) == 30 and sum(v[0] == "fail" for v in dead) == 10
    assert sum("dead.example" in s for s in asked) == 10                 # ten knocks, not forty
    assert all(v[0] == "ok" for k, v in res.items() if "fine.example" in k[0])
    assert stats["not_asked"] == sum(v[0] == sweep.NOT_ASKED for v in dead)
    assert sweep.HOST_SLOW_PAUSE in pauses and sweep.HOST_SLOWER_PAUSE in pauses   # it slowed down before it stopped


def test_refusals_in_a_row_stop_the_asking_too_and_say_so():
    services = [(svc("waf.example", i), "arcgis-mapserver") for i in range(30)]

    async def check(c, s, p):
        return "fail", "HTTP 403", [], False

    res, _, _ = run(services, check)
    notes = [v[1] for v in res.values() if v[0] == sweep.NOT_ASKED]
    assert len(notes) == 20 and notes[0].startswith("not asked: host refusing after 10 services in a row (HTTP 403)")


def test_errors_of_its_own_never_stop_the_asking():
    services = [(svc("tokens.example", i), "arcgis-mapserver") for i in range(30)]

    async def check(c, s, p):
        return "fail", "{'code': 499, 'message': 'Token Required'}", [], False

    res, _, pauses = run(services, check)
    assert all(v[0] == "fail" for v in res.values()) and len(res) == 30 and pauses == []


def test_a_host_that_stumbles_once_is_slowed_and_then_let_go():
    services = [(svc("big.example", i), "arcgis-mapserver") for i in range(100)]
    calls = {"n": 0}

    async def check(c, s, p):
        calls["n"] += 1
        return ("fail", "HTTP 503", [], False) if calls["n"] == 1 else ("ok", "0 layers", [], False)

    res, stats, pauses = run(services, check)
    assert sum(v[0] == "ok" for v in res.values()) == 99 and not stats["not_asked"]
    assert sweep.HOST_RECOVERED - 2 <= len(pauses) <= sweep.HOST_RECOVERED + 2 and set(pauses) == {sweep.HOST_SLOW_PAUSE}


def test_a_curated_service_is_asked_whatever_its_host_is_doing():
    services = [(svc("dead.example", i), "arcgis-mapserver") for i in range(40)]
    always = frozenset(services[-3:])

    async def check(c, s, p):
        return "fail", "TimeoutError: ", [], True

    res, _, _ = run(services, check, always=always)
    assert all(res[k][0] == "fail" for k in always)


def test_a_host_that_answers_its_second_look_gets_everything_asked_again():
    services = [(svc("slow.example", i), "arcgis-mapserver") for i in range(60)]
    calls = {"n": 0}

    async def check(c, s, p):
        calls["n"] += 1
        return ("fail", "TimeoutError: ", [], True) if calls["n"] <= 10 else ("ok", "0 layers", [], False)

    res, stats, _ = run(services, check, seconds=1300)   # long enough to leave time for the second look
    assert all(v[0] == "ok" for v in res.values()), {v[0] for v in res.values()}
    assert stats["woken_hosts"] == 1 and stats["woken_retried"] >= 48


# --- the look from another network

def test_elsewhere_asks_about_one_failing_service_a_host_and_leaves_out_what_it_couldnt_ask():
    pop, st = world(n=3, status="fail")
    pop2, st2 = world(host="other.example", n=2, status="fail")
    state = pd.concat([st, st2])
    sent = []

    def post(url, key, batch):
        sent.append(batch)
        return {"results": [{"url": b["url"], "reached": True, "answers": "other.example" in b["url"]} for b in batch]
                + [{"url": "https://evil.example/x", "answers": True}, {"url": batch[0]["url"] + "x", "reached": None}]}

    seen = elsewhere.look(["big.example", "other.example", "unknown.example"], state, post=post)
    assert seen == {"big.example": False, "other.example": True}
    assert sent == [[{"url": svc("big.example", 0), "protocol": "arcgis-mapserver"}, {"url": svc("other.example", 0), "protocol": "arcgis-mapserver"}]]
    assert elsewhere.look(["big.example"], state, url="", key="") == {}

    def broken(url, key, batch):
        raise OSError("down")

    assert elsewhere.look(["big.example"], state, post=broken) == {}

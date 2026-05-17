"""Agent 09 – Migration Summary Agent (Terminal Node).

Aggregates the results of the entire migration run into a comprehensive
summary with handled/unhandled scenario breakdown.
"""
from datetime import datetime
from app.agents.state import MigrationState


async def summary_agent(state: MigrationState) -> MigrationState:
    inventory = state.get("asset_inventory", [])
    plan = state.get("migration_plan", [])
    verification_scores = state.get("verification_scores", {})
    publish_results = state.get("publish_results", [])
    hil_queue = state.get("hil_queue", [])
    remediation_log = state.get("remediation_log", [])

    total = len(inventory)
    assessed = total
    planned = len(plan)
    executed = len(verification_scores)
    published = len(publish_results)

    pass_count = sum(1 for s in verification_scores.values() if s.get("composite_score", 0) >= 90)
    warn_count = sum(1 for s in verification_scores.values() if 70 <= s.get("composite_score", 0) < 90)
    fail_count = sum(1 for s in verification_scores.values() if s.get("composite_score", 0) < 70)

    per_asset_table = []
    for task in plan:
        asset_id = task["asset_id"]
        score_data = verification_scores.get(asset_id, {})
        pub = next((p for p in publish_results if p["asset_id"] == asset_id), {})
        per_asset_table.append({
            "source_name": task["asset_name"],
            "type": task.get("classification", task["complexity"]),
            "strategy": task["strategy"],
            "score": score_data.get("composite_score", 0),
            "status": _determine_status(score_data, pub),
            "publish_url": pub.get("publish_url", ""),
        })

    handled_scenarios = _identify_handled_scenarios(plan, verification_scores)
    unhandled_scenarios = _identify_unhandled_scenarios(
        plan, verification_scores, state.get("unsupported_patterns", [])
    )

    scores_list = [s.get("composite_score", 0) for s in verification_scores.values()]
    avg_score = sum(scores_list) / len(scores_list) if scores_list else 0.0

    start_time = state.get("audit_entries", [{}])[0].get("timestamp", "")
    end_time = datetime.utcnow().isoformat()

    summary = {
        "migration_id": state["migration_id"],
        "migration_name": state.get("migration_name", ""),
        "source_platform": state["source_platform"],
        "totals": {
            "assessed": assessed,
            "planned": planned,
            "executed": executed,
            "verified": pass_count + warn_count,
            "published": published,
        },
        "verification_summary": {
            "pass": pass_count,
            "pass_pct": round((pass_count / max(executed, 1)) * 100, 1),
            "warning": warn_count,
            "warning_pct": round((warn_count / max(executed, 1)) * 100, 1),
            "fail": fail_count,
            "fail_pct": round((fail_count / max(executed, 1)) * 100, 1),
            "average_score": round(avg_score, 2),
        },
        "per_asset_table": per_asset_table,
        "handled_scenarios": handled_scenarios,
        "unhandled_scenarios": unhandled_scenarios,
        "hil_decisions": [
            {
                "hil_id": h["hil_id"],
                "asset_id": h["asset_id"],
                "trigger_reason": h["trigger_reason"],
                "status": h["status"],
            }
            for h in hil_queue
        ],
        "remediation_summary": {
            "total_actions": len(remediation_log),
            "actions_by_type": _count_by_type(remediation_log),
        },
        "time_metrics": {
            "start": start_time,
            "end": end_time,
            "total_eta_minutes": state.get("total_eta_minutes", 0),
        },
        "generated_at": datetime.utcnow().isoformat(),
    }

    await _emit_event(state, "summary", "generated", {
        "total_assets": total,
        "pass_rate": summary["verification_summary"]["pass_pct"],
    })

    return {
        **state,
        "migration_summary": summary,
    }


def _determine_status(score_data: dict, pub: dict) -> str:
    if pub.get("publish_url"):
        return "published"
    score = score_data.get("composite_score", 0)
    if score >= 90:
        return "verified"
    elif score >= 70:
        return "warning"
    elif score > 0:
        return "failed"
    return "pending"


def _identify_handled_scenarios(plan: list, scores: dict) -> list[str]:
    handled = set()
    for task in plan:
        score = scores.get(task["asset_id"], {}).get("composite_score", 0)
        if score >= 70:
            handled.add(task.get("classification", "UnknownReport"))
    return sorted(handled)


def _identify_unhandled_scenarios(plan: list, scores: dict, unsupported: list) -> list[dict]:
    unhandled = []
    for task in plan:
        score = scores.get(task["asset_id"], {}).get("composite_score", 0)
        if score < 70:
            unhandled.append({
                "asset_name": task["asset_name"],
                "type": task.get("classification", ""),
                "reason": "Verification score below threshold after max retries",
            })
    for pattern in unsupported:
        unhandled.append({
            "asset_name": pattern,
            "type": "Unsupported",
            "reason": "Source pattern not supported for automated migration",
        })
    return unhandled


def _count_by_type(log: list) -> dict:
    counts: dict = {}
    for entry in log:
        t = entry.get("action_type", "Unknown")
        counts[t] = counts.get(t, 0) + 1
    return counts


async def _emit_event(state: MigrationState, agent: str, event_type: str, data: dict):
    entry = {
        "migration_id": state["migration_id"],
        "agent": agent,
        "event": event_type,
        "data": data,
        "timestamp": datetime.utcnow().isoformat(),
    }
    state.setdefault("events", []).append(entry)
    state.setdefault("audit_entries", []).append({**entry, "actor": "system"})

"""W14A. Estimate trained use from department work shares and licensed audiences."""

from math import fsum

from . import implementation, portfolio, training_audience

NAME = "Trained use of deployed applications"
LABEL = (
    "Department estimate",
    "For each deployed application, multiply the smaller of licence coverage and departmental adoption by the trained share of licences. Average across applications in each department, then weight by system users.",
    "Deployment records, licences, product training and modeled adoption",
)


def measure(pack, firm, units, t):
    groups = pack["unit_groups"]
    total = sum(group["users"] for group in groups.values())
    targets = firm.train_existing_targets
    # Preserve basic skills training as a separate, ungraded reach estimate.
    general = {
        key: max(
            (
                targets.get(system, 0)
                for system, audience in pack["baseline_targets"].items()
                if key in audience
            ),
            default=0,
        )
        for key in groups
    }
    products = {key: [] for key in groups}
    active = set()
    pending_seats = pending_trained = 0
    for option in sorted(firm.options.values(), key=lambda o: o.key):
        if option.key in portfolio.HOSTS:
            continue
        trained = training_audience.effective_share(option, targets)
        if not 0 <= trained <= 1 or not 0 <= option.licences <= 1:
            raise ValueError("Invalid training or licence share")
        if option.live_age(t) is None or not implementation.active(
            firm.register[implementation.STATE], firm.register["owner"], option.key
        ):
            seats = training_audience.licensed_users(
                pack, option.unit_scope, option.licences
            )
            pending_seats += seats
            pending_trained += seats * trained
            continue
        active.add(option.key)
        for key, scope in option.unit_scope.items():
            if scope > 0:
                products[key].append((option, trained))

    contributions = []
    basic = 0
    details = []
    for key, group in groups.items():
        users = group["users"]
        adoption = units[key]["adoption"]
        if not 0 <= adoption <= 1 or not 0 <= general[key] <= 1:
            raise ValueError("Invalid training or adoption share")
        basic += users * general[key]
        apps = products[key]
        common = {
            "Department": group["name"],
            "System users": users,
            "Basic training reach (%)": round(100 * general[key], 2),
            "Department adoption (%)": round(100 * adoption, 2),
        }
        if not apps:
            details.append(
                {
                    **common,
                    "Application": "No deployed application",
                    "User equivalents": 0,
                }
            )
        for option, trained in apps:
            credit = users * min(option.licences, adoption) * trained / len(apps)
            contributions.append(credit)
            details.append(
                {
                    **common,
                    "Application": pack["options"][option.key]["name"],
                    "Licence coverage (%)": round(100 * option.licences, 2),
                    "Trained licences (%)": round(100 * trained, 2),
                    "Applications in department": len(apps),
                    "User equivalents": round(credit, 4),
                }
            )
    numerator = min(total, fsum(contributions))
    return dict(
        value=numerator / total,
        numerator=numerator,
        denominator=total,
        status="Basic training and preparation for inactive products are tracked separately. Adoption is estimated at department level.",
        details=details,
        summary=dict(
            basic_reach=basic / total,
            inactive_readiness=pending_trained / pending_seats
            if pending_seats
            else None,
            deployed_apps=len(active),
        ),
    )

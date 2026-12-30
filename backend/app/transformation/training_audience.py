"""Licensed training and support for the v9 competition.

Scope weights allocate influence among units. Every unit with positive scope
contributes its users once to the audience, regardless of that weight.
"""


def licensed_users(pack, scope, licences):
    return licences * sum(
        pack["unit_groups"][unit]["users"]
        for unit, weight in scope.items()
        if weight > 0
    )


def effective_share(option, targets):
    """Fraction of licensed users reached, assuming overlapping classes."""
    rollout = option.train if option.rollout != "none" else 0.0
    return max(rollout, targets.get(option.key, 0.0))


def support_users(pack, firm, option, floor):
    """Use prior realized work share per unit, bounded by licensed capacity.

    Realized work share is already relative to the full unit population.
    The startup allowance, in contrast, applies only to licensed users.
    """
    return sum(
        pack["unit_groups"][unit]["users"]
        * min(
            option.licences,
            max(
                option.licences * floor,
                firm.unit_state[unit].get("adoption", 0.0),
            ),
        )
        for unit, weight in option.unit_scope.items()
        if weight > 0
    )

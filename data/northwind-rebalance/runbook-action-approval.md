# Northwind Ops Action Runbook (published, v2.1)

> Section 2: Rebalance plans
> 2.1 The agent proposes a rebalance plan for a zone that is short of drivers.
> 2.2 A marketplace operator approves every rebalance plan before the workflow executes it.

> Section 3: Approval validity
> 3.1 An approval stays valid for 45 minutes. After 45 minutes the plan needs a new approval.

> Section 4: Outcome check
> 4.1 After execution, the workflow checks the zone after 8 minutes.
> 4.2 If the zone has not recovered, the workflow revokes the incentive and reverts surge pricing.

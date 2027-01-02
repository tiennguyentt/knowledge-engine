# Northwind Ops: Kickoff meeting (zone rebalance actions)

**Attendees:** Product Lead, Engineering Lead, Marketplace Ops Lead
**Topic:** Agent actions that rebalance driver supply in a zone

---

**Product Lead:** When a zone stays short of drivers, the agent proposes a rebalance plan. The plan sends a driver incentive and adjusts surge pricing in that zone.

**Marketplace Ops Lead:** Does the agent run the plan by itself?

**Product Lead:** Yes. The agent executes the rebalance plan automatically when the zone is short of drivers. No approval step.

**Engineering Lead:** How long does an approval stay valid?

**Product Lead:** An approval stays valid for 45 minutes.

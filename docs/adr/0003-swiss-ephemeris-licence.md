# ADR 0003: Swiss Ephemeris Licence Compliance

## Status
Accepted

## Context
The Swiss Ephemeris (developed by Astrodienst) is dual-licensed:
1. GNU Affero General Public License (AGPL) v2 or later.
2. Commercial license from Astrodienst AG for proprietary and closed-source commercial applications.

## Decision
During local development and open evaluation, we operate under the standard AGPL model with clear module boundaries (`app/engine` operates as an independent, isolated calculation module). Free use fits an open-source (AGPL-compatible) release. A closed-source commercial launch needs a paid licence, so decide before monetising.

## Consequences
- The project is licensed under AGPL-3.0 while operating on free resources.
- Clean legal boundary maintained by isolating Swiss Ephemeris calculations strictly inside `app/engine`.
- If and when commercial monetization or closed-source distribution is adopted, an official Astrodienst commercial license must be acquired.

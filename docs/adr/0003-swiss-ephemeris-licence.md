# ADR 0003: Swiss Ephemeris Licence Compliance

## Status
Proposed / Under Evaluation

## Context
The Swiss Ephemeris (developed by Astrodienst) is dual-licensed:
1. GNU Affero General Public License (AGPL) v2 or later.
2. Commercial license from Astrodienst AG for proprietary and closed-source commercial applications.

## Decision
During local development and open evaluation, we operate under the standard AGPL model with clear microservice boundaries (`calc-service` operates as an independent service). Before general availability (GA) and launching commercial subscription tiers, we must purchase the commercial license or maintain open-source compliance for the calculation module.

## Consequences
- Clean legal boundary maintained by isolating Swiss Ephemeris inside `calc-service`.
- No proprietary code pollution across the core Spring Boot backend or frontend.

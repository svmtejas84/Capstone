# Spatial feasibility — descriptive only

Coordinates come from `../gate_l0/station_eligibility.csv`; tiers from `measurement_evidence_register.csv`. Great-circle distances use a 6371.0088 km sphere. No final holdout is selected.

| Candidate set | Stations | Pairwise min / median / p90 / max (km) | Nearest-neighbor median / max (km) | Site types |
|---|---:|---|---|---|
| all35_R_plus_P | 35 | 0.60 / 10.13 / 19.54 / 32.13 | 1.65 / 5.85 | Industrial 2, Kerbside 2, Roadside 21, Suburban 2, Urban Background 8 |
| R_qualifying31_R_only | 31 | 0.60 / 9.42 / 17.72 / 29.04 | 1.65 / 5.85 | Industrial 2, Kerbside 1, Roadside 20, Suburban 1, Urban Background 7 |
| tier_A_R_only | 0 | NA | NA |  |
| tier_A_plus_B_R_plus_P | 27 | 1.12 / 9.37 / 17.78 / 32.13 | 1.96 / 9.99 | Industrial 1, Kerbside 1, Roadside 16, Suburban 2, Urban Background 7 |
| tier_A_plus_B_R_qualifying | 25 | 1.12 / 8.61 / 15.66 / 23.68 | 1.86 / 5.85 | Industrial 1, Kerbside 1, Roadside 15, Suburban 1, Urban Background 7 |

## All 35 coordinates and nearest neighbors

| Site | Tier | Local authority | Type | Latitude | Longitude | Nearest candidate | Distance (km) |
|---|---|---|---|---:|---:|---|---:|
| BL0 | C | Camden | Urban Background | 51.522287 | -0.125848 | CE3 | 1.53 |
| BQ7 | B | Bexley | Urban Background | 51.4946486813055 | 0.137279111232178 | BX2 | 1.56 |
| BQ9 | B | Bexley | Suburban | 51.4659832746662 | 0.184877126994369 | BX2 | 3.28 |
| BT4 | B | Brent | Roadside | 51.552476 | -0.258089 | BT5 | 0.64 |
| BT5 | C | Brent | Industrial | 51.552656 | -0.248774 | BT4 | 0.64 |
| BT6 | C | Brent | Roadside | 51.537799 | -0.247793 | BT5 | 1.65 |
| BT8 | C | Brent | Roadside | 51.5324054617809 | -0.217718908639377 | BT6 | 2.16 |
| BX2 | B | Bexley | Suburban | 51.4906102082147 | 0.158914493927518 | BQ7 | 1.56 |
| BY7 | B | Bromley | Roadside | 51.405546 | 0.018882 | GR9 | 5.85 |
| CD1 | C | Camden | Kerbside | 51.544219 | -0.175284 | BT8 | 3.22 |
| CE2 | B | Westminster | Roadside | 51.5075819137762 | -0.133068372704093 | CE3 | 0.60 |
| CE3 | C | Westminster | Roadside | 51.5113771448991 | -0.139249367757023 | CE2 | 0.60 |
| CR8 | B | Croydon | Urban Background | 51.4100146321438 | -0.127520139142022 | ST5 | 2.50 |
| CW3 | B | Hackney | Urban Background | 51.5029878731458 | -0.0180219908165375 | TH4 | 1.50 |
| GB0 | B | Bexley | Roadside | 51.4563 | 0.085606 | GR9 | 3.11 |
| GN0 | B | Greenwich | Roadside | 51.490532 | 0.074003 | GN3 | 1.51 |
| GN3 | B | Greenwich | Roadside | 51.486957 | 0.095111 | GN0 | 1.51 |
| GN6 | C | Greenwich | Roadside | 51.4937746695818 | 0.0107796237032558 | TL6 | 1.31 |
| GR9 | B | Greenwich | Roadside | 51.456357 | 0.040725 | GB0 | 3.11 |
| HP1 | B | Lewisham | Urban Background | 51.4496728960354 | -0.0374153592115306 | LW2 | 2.82 |
| LB4 | B | Lambeth | Kerbside | 51.464113541162 | -0.11458102695123 | SKB | 2.13 |
| LW2 | B | Lewisham | Roadside | 51.474954 | -0.039641 | LW5 | 1.12 |
| LW5 | B | Lewisham | Urban Background | 51.4795312838203 | -0.0252606031340197 | LW2 | 1.12 |
| NM2 | B | Newham | Roadside | 51.537598 | -0.002138 | TH4 | 2.55 |
| NM3 | B | Newham | Urban Background | 51.514727 | 0.014554 | TL6 | 1.28 |
| SK6 | B | Southwark | Urban Background | 51.4931557048667 | -0.101527038274853 | SK8 | 1.86 |
| SK8 | B | Southwark | Roadside | 51.5013906712066 | -0.0782034373606952 | SKA | 1.82 |
| SK9 | B | Southwark | Roadside | 51.4804994936467 | -0.0595528932573422 | LW2 | 1.51 |
| SKA | B | Southwark | Roadside | 51.4965604167321 | -0.0530504472531612 | SK8 | 1.82 |
| SKB | B | Southwark | Roadside | 51.4735803479615 | -0.0877818536754426 | SK9 | 2.10 |
| SKC | B | Southwark | Roadside | 51.442633 | -0.077653974 | HP1 | 2.90 |
| ST5 | B | Sutton | Industrial | 51.389286904505 | -0.141661524779893 | CR8 | 2.50 |
| TH4 | B | Tower Hamlets | Roadside | 51.5150461674013 | -0.00841849265642741 | CW3 | 1.50 |
| TL6 | C | Newham | Roadside | 51.503858 | 0.020574415 | NM3 | 1.28 |
| WMD | B | Westminster | Roadside | 51.4922482333024 | -0.147114752900186 | CE2 | 1.96 |

## Interpretation

The API authority labels span 14 names; Southwark contributes six stations, while several labels contribute one. CW3 is named `Tower Hamlets - Jubilee Park` in the LAQN site record but its API local-authority field says `Hackney`; authority summaries therefore use the supplied field and this mismatch needs provider confirmation. Site types are mixed, with roadside stations predominating. Among Tier A+B under R+P, BT4's nearest other Tier A+B site is 9.99 km away; BT4 falls below the R-only two-year screen. Among the 25 Tier A+B R-qualified sites, BY7 is farthest from its nearest peer at 5.85 km. These are descriptive isolation flags, not inclusion cutoffs. Pairwise and nearest-neighbor distances quantify clustering but do not establish independence of any selected station: future spatial holdouts need a supervisor-approved protocol and checks against duplicate/replacement sites. The ratified-only and Tier A+B rows show how spatial support contracts under measurement policy. The Tier A set is empty because no full dated model/equivalence history has yet been recovered.

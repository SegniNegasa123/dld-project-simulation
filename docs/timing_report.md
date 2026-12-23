# Static Timing Analysis (worst-case delays, VCC = 4.5 V class)

Critical path: **227 ns** (incl. 20 ns set-up) -> **f_max = 4.41 MHz**

Operating clock 26.7 Hz (NE555, period 37.5 ms): slack = 37,499,773 ns -> margin factor x165,198

## Critical path

| # | Arc | Arrival |
|---|-----|---------|
| 1 | U3.CP->Q_2 (74HC74) D | 44 ns |
| 2 | U4.nE_2->nY1_2 (74HC139) YW_N | 79 ns |
| 3 | U14.A_1->Y_1 (74HC00) P0 | 97 ns |
| 4 | U7.B0->QALTB (74HC85) LT | 152 ns |
| 5 | U13.A_4->Y_4 (74HC04) GE | 167 ns |
| 6 | U16.D_1->Y_1 (74HC21) READY | 187 ns |
| 7 | U15.A_1->Y_1 (74HC11) GO | 207 ns |
| 8 | set-up of U3.D_1 | 227 ns |

## Ten worst endpoints

| Endpoint | Net | Required period |
|---|---|---|
| U3.D_1 | GO | 227 ns |
| U20.nE2 | GO | 227 ns |
| U9.D0 | Y0 | 212 ns |
| U9.D1 | Y1 | 212 ns |
| U9.D2 | Y2 | 212 ns |
| U9.D3 | Y3 | 212 ns |
| U9.nE1 | LD_N | 165 ns |
| U3.D_2 | D_NEXT | 137 ns |
| U10.CET | W | 119 ns |
| U11.CET | J | 119 ns |

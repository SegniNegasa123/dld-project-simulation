# Wiring table

Generated from `design/netlist.py`. Pin numbers are the physical DIP pins (pin 1 next to the notch).
`/X` or `nX` means active LOW. Pin names follow the datasheets with 0-based bit numbers.

Board connections: every DIP-switch and push-button net has a 10 kΩ pull-down (RESET_N a 10 kΩ pull-up
plus 22 µF to GND and the RESET button to GND). LEDs connect from their net through 1 kΩ to GND.
Segment outputs of U18/U19 drive DS1/DS2 through 330 Ω; the displays' common cathodes go to GND.


## U1 · 74HC175

Quad D flip-flop, common clock, async clear, Q and /Q. Button synchronizer (stage 1) + reset synchronizer stage 1.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | nMR | RESET_N | in | U2.1 U3.1 U3.13 SB4 |
| 2 | Q0 | S_INS | out | U2.4 U16.9 |
| 3 | nQ0 | not connected | out |  |
| 4 | D0 | BTN_INS | in | SB1 |
| 5 | D1 | BTN_BUY | in | SB2 |
| 6 | nQ1 | not connected | out |  |
| 7 | Q1 | S_BUY | out | U2.5 U15.2 |
| 8 | GND | GND | power |  |
| 9 | CP | CLK | in | U2.9 U3.3 U3.11 U9.7 U20.7 U10.2 U11.2 U12.2 U21.3 (NE555 OUT) |
| 10 | Q2 | S_CAN | out | U2.12 U15.3 |
| 11 | nQ2 | not connected | out |  |
| 12 | D2 | BTN_CAN | in | SB3 |
| 13 | D3 | VCC | in |  |
| 14 | nQ3 | not connected | out |  |
| 15 | Q3 | RST_S1 | out | U2.13 |
| 16 | VCC | VCC | power |  |

## U2 · 74HC175

Quad D flip-flop, common clock, async clear, Q and /Q. Edge detector (stage 2) + reset synchronizer stage 2.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | nMR | RESET_N | in | U1.1 U3.1 U3.13 SB4 |
| 2 | Q0 | not connected | out |  |
| 3 | nQ0 | NP_INS | out | U16.10 |
| 4 | D0 | S_INS | in | U1.2 U16.9 |
| 5 | D1 | S_BUY | in | U1.7 U15.2 |
| 6 | nQ1 | NP_BUY | out | U15.13 |
| 7 | Q1 | not connected | out |  |
| 8 | GND | GND | power |  |
| 9 | CP | CLK | in | U1.9 U3.3 U3.11 U9.7 U20.7 U10.2 U11.2 U12.2 U21.3 (NE555 OUT) |
| 10 | Q2 | not connected | out |  |
| 11 | nQ2 | NP_CAN | out | U15.4 |
| 12 | D2 | S_CAN | in | U1.10 U15.3 |
| 13 | D3 | RST_S1 | in | U1.15 |
| 14 | nQ3 | RST_SYNC | out | U9.15 U20.15 |
| 15 | Q3 | RST_N_SYNC | out | U10.9 U11.9 U12.9 |
| 16 | VCC | VCC | power |  |

## U3 · 74HC74

Dual D flip-flop with async set/reset. FSM state register: FF1 = VEND, FF2 = DONE.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | nRD_1 | RESET_N | in | U1.1 U2.1 U3.13 SB4 |
| 2 | D_1 | GO | in | U20.10 U15.12 |
| 3 | CP_1 | CLK | in | U1.9 U2.9 U3.11 U9.7 U20.7 U10.2 U11.2 U12.2 U21.3 (NE555 OUT) |
| 4 | nSD_1 | VCC | in |  |
| 5 | Q_1 | V | out | U8.1 U20.9 U10.7 U11.7 U12.7 U17.4 U17.9 LED D4 |
| 6 | nQ_1 | V_N | out | U14.12 U15.5 |
| 7 | GND | GND | power |  |
| 8 | nQ_2 | not connected | out |  |
| 9 | Q_2 | D | out | U4.3 U4.15 U15.9 U17.10 LED D6 |
| 10 | nSD_2 | VCC | in |  |
| 11 | CP_2 | CLK | in | U1.9 U2.9 U3.3 U9.7 U20.7 U10.2 U11.2 U12.2 U21.3 (NE555 OUT) |
| 12 | D_2 | D_NEXT | in | U14.11 |
| 13 | nRD_2 | RESET_N | in | U1.1 U2.1 U3.1 SB4 |
| 14 | VCC | VCC | power |  |

## U4 · 74HC139

Dual 2-to-4 line decoder, active-low outputs. 1: FSM minterm generator (m2 = D·/CLR)   2: product-select decoder.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | nE_1 | GND | in |  |
| 2 | A0_1 | CLR | in | U8.15 U15.6 U17.5 U17.11 |
| 3 | A1_1 | D | in | U3.9 U4.15 U15.9 U17.10 LED D6 |
| 4 | nY0_1 | not connected | out |  |
| 5 | nY1_1 | not connected | out |  |
| 6 | nY2_1 | M2_N | out | U14.13 |
| 7 | nY3_1 | not connected | out |  |
| 8 | GND | GND | power |  |
| 9 | nY3_2 | YB_N | out | U13.5 U14.5 U14.10 |
| 10 | nY2_2 | YJ_N | out | U13.3 U14.2 U14.9 |
| 11 | nY1_2 | YW_N | out | U13.1 U14.1 U14.4 |
| 12 | nY0_2 | SEL_OK | out | U6.11 U16.2 |
| 13 | A1_2 | SL1 | in | U20.4 |
| 14 | A0_2 | SL0 | in | U20.3 |
| 15 | nE_2 | D | in | U3.9 U4.3 U15.9 U17.10 LED D6 |
| 16 | VCC | VCC | power |  |

## U5 · 74HC283

4-bit binary full adder with fast carry. Credit adder: SUM = CREDIT + COIN.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | S1 | SUM1 | out | U8.5 |
| 2 | B1 | K10 | in | SW1-2 |
| 3 | A1 | C1 | in | U6.3 U7.12 U9.4 U18.7 |
| 4 | S0 | SUM0 | out | U8.2 |
| 5 | A0 | C0 | in | U6.5 U7.10 U9.3 U19.7 U19.2 |
| 6 | B0 | K5 | in | SW1-1 |
| 7 | CIN | GND | in |  |
| 8 | GND | GND | power |  |
| 9 | COUT | OVF | out | U13.11 |
| 10 | S3 | SUM3 | out | U8.14 |
| 11 | B3 | GND | in |  |
| 12 | A3 | C3 | in | U6.12 U7.15 U9.6 U18.2 |
| 13 | S2 | SUM2 | out | U8.11 |
| 14 | A2 | C2 | in | U6.14 U7.13 U9.5 U18.1 |
| 15 | B2 | K20 | in | SW1-3 |
| 16 | VCC | VCC | power |  |

## U6 · 74HC283

4-bit binary full adder with fast carry. Change subtractor: DIFF = CREDIT + (-PRICE).

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | S1 | DIFF1 | out | U8.6 |
| 2 | B1 | P2 | in | U7.14 U14.8 |
| 3 | A1 | C1 | in | U5.3 U7.12 U9.4 U18.7 |
| 4 | S0 | DIFF0 | out | U8.3 |
| 5 | A0 | C0 | in | U5.5 U7.10 U9.3 U19.7 U19.2 |
| 6 | B0 | P0 | in | U7.9 U14.3 |
| 7 | CIN | GND | in |  |
| 8 | GND | GND | power |  |
| 9 | COUT | NBORROW | out |  |
| 10 | S3 | DIFF3 | out | U8.13 |
| 11 | B3 | SEL_OK | in | U4.12 U16.2 |
| 12 | A3 | C3 | in | U5.12 U7.15 U9.6 U18.2 |
| 13 | S2 | DIFF2 | out | U8.10 |
| 14 | A2 | C2 | in | U5.14 U7.13 U9.5 U18.1 |
| 15 | B2 | W | in | U10.10 U13.2 |
| 16 | VCC | VCC | power |  |

## U7 · 74HC85

4-bit magnitude comparator. Payment comparator: CREDIT vs PRICE.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | B3 | GND | in |  |
| 2 | IALTB | GND | in |  |
| 3 | IAEQB | VCC | in |  |
| 4 | IAGTB | GND | in |  |
| 5 | QAGTB | GT | out | U15.10 |
| 6 | QAEQB | EQ | out |  |
| 7 | QALTB | LT | out | U13.9 LED D2 |
| 8 | GND | GND | power |  |
| 9 | B0 | P0 | in | U6.6 U14.3 |
| 10 | A0 | C0 | in | U5.5 U6.5 U9.3 U19.7 U19.2 |
| 11 | B1 | P1 | in | U14.6 |
| 12 | A1 | C1 | in | U5.3 U6.3 U9.4 U18.7 |
| 13 | A2 | C2 | in | U5.14 U6.14 U9.5 U18.1 |
| 14 | B2 | P2 | in | U6.2 U14.8 |
| 15 | A3 | C3 | in | U5.12 U6.12 U9.6 U18.2 |
| 16 | VCC | VCC | power |  |

## U8 · 74HC157

Quad 2-input multiplexer with enable (outputs LOW when /E=1). Register input mux: SUM / DIFF / 0 (sync clear via /E).

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | S | V | in | U3.5 U20.9 U10.7 U11.7 U12.7 U17.4 U17.9 LED D4 |
| 2 | I0_1 | SUM0 | in | U5.4 |
| 3 | I1_1 | DIFF0 | in | U6.4 |
| 4 | Y_1 | Y0 | out | U9.14 |
| 5 | I0_2 | SUM1 | in | U5.1 |
| 6 | I1_2 | DIFF1 | in | U6.1 |
| 7 | Y_2 | Y1 | out | U9.13 |
| 8 | GND | GND | power |  |
| 9 | Y_3 | Y2 | out | U9.12 |
| 10 | I1_3 | DIFF2 | in | U6.13 |
| 11 | I0_3 | SUM2 | in | U5.13 |
| 12 | Y_4 | Y3 | out | U9.11 |
| 13 | I1_4 | DIFF3 | in | U6.10 |
| 14 | I0_4 | SUM3 | in | U5.10 |
| 15 | nE | CLR | in | U4.2 U15.6 U17.5 U17.11 |
| 16 | VCC | VCC | power |  |

## U9 · 74HC173

4-bit D register, load enable, async clear, 3-state. Credit / change register (accumulator).

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | OE1 | GND | in |  |
| 2 | OE2 | GND | in |  |
| 3 | Q0 | C0 | out | U5.5 U6.5 U7.10 U19.7 U19.2 |
| 4 | Q1 | C1 | out | U5.3 U6.3 U7.12 U18.7 |
| 5 | Q2 | C2 | out | U5.14 U6.14 U7.13 U18.1 |
| 6 | Q3 | C3 | out | U5.12 U6.12 U7.15 U18.2 |
| 7 | CP | CLK | in | U1.9 U2.9 U3.3 U3.11 U20.7 U10.2 U11.2 U12.2 U21.3 (NE555 OUT) |
| 8 | GND | GND | power |  |
| 9 | nE1 | LD_N | in | U17.6 |
| 10 | nE2 | GND | in |  |
| 11 | D3 | Y3 | in | U8.12 |
| 12 | D2 | Y2 | in | U8.9 |
| 13 | D1 | Y1 | in | U8.7 |
| 14 | D0 | Y0 | in | U8.4 |
| 15 | MR | RST_SYNC | in | U2.14 U20.15 |
| 16 | VCC | VCC | power |  |

## U20 · 74HC173

4-bit D register, load enable, async clear, 3-state. Selection register: freezes SEL on the BUY edge and while dispensing.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | OE1 | GND | in |  |
| 2 | OE2 | GND | in |  |
| 3 | Q0 | SL0 | out | U4.14 |
| 4 | Q1 | SL1 | out | U4.13 |
| 5 | Q2 | not connected | out |  |
| 6 | Q3 | not connected | out |  |
| 7 | CP | CLK | in | U1.9 U2.9 U3.3 U3.11 U9.7 U10.2 U11.2 U12.2 U21.3 (NE555 OUT) |
| 8 | GND | GND | power |  |
| 9 | nE1 | V | in | U3.5 U8.1 U10.7 U11.7 U12.7 U17.4 U17.9 LED D4 |
| 10 | nE2 | GO | in | U3.2 U15.12 |
| 11 | D3 | GND | in |  |
| 12 | D2 | GND | in |  |
| 13 | D1 | SEL1 | in | SW1-4 |
| 14 | D0 | SEL0 | in | SW1-5 |
| 15 | MR | RST_SYNC | in | U2.14 U9.15 |
| 16 | VCC | VCC | power |  |

## U10 · 74HC161

4-bit sync binary counter, sync load, async clear. Water inventory (holds ~stock, init 5).

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | nMR | VCC | in |  |
| 2 | CP | CLK | in | U1.9 U2.9 U3.3 U3.11 U9.7 U20.7 U11.2 U12.2 U21.3 (NE555 OUT) |
| 3 | D0 | GND | in |  |
| 4 | D1 | VCC | in |  |
| 5 | D2 | GND | in |  |
| 6 | D3 | VCC | in |  |
| 7 | CEP | V | in | U3.5 U8.1 U20.9 U11.7 U12.7 U17.4 U17.9 LED D4 |
| 8 | GND | GND | power |  |
| 9 | nPE | RST_N_SYNC | in | U2.15 U11.9 U12.9 |
| 10 | CET | W | in | U6.15 U13.2 |
| 11 | Q3 | QW3 | out |  |
| 12 | Q2 | QW2 | out |  |
| 13 | Q1 | QW1 | out |  |
| 14 | Q0 | QW0 | out |  |
| 15 | TC | TC_W | out | U17.1 |
| 16 | VCC | VCC | power |  |

## U11 · 74HC161

4-bit sync binary counter, sync load, async clear. Juice inventory (holds ~stock, init 3).

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | nMR | VCC | in |  |
| 2 | CP | CLK | in | U1.9 U2.9 U3.3 U3.11 U9.7 U20.7 U10.2 U12.2 U21.3 (NE555 OUT) |
| 3 | D0 | GND | in |  |
| 4 | D1 | GND | in |  |
| 5 | D2 | VCC | in |  |
| 6 | D3 | VCC | in |  |
| 7 | CEP | V | in | U3.5 U8.1 U20.9 U10.7 U12.7 U17.4 U17.9 LED D4 |
| 8 | GND | GND | power |  |
| 9 | nPE | RST_N_SYNC | in | U2.15 U10.9 U12.9 |
| 10 | CET | J | in | U13.4 |
| 11 | Q3 | QJ3 | out |  |
| 12 | Q2 | QJ2 | out |  |
| 13 | Q1 | QJ1 | out |  |
| 14 | Q0 | QJ0 | out |  |
| 15 | TC | TC_J | out | U17.2 |
| 16 | VCC | VCC | power |  |

## U12 · 74HC161

4-bit sync binary counter, sync load, async clear. Biscuit inventory (holds ~stock, init 2).

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | nMR | VCC | in |  |
| 2 | CP | CLK | in | U1.9 U2.9 U3.3 U3.11 U9.7 U20.7 U10.2 U11.2 U21.3 (NE555 OUT) |
| 3 | D0 | VCC | in |  |
| 4 | D1 | GND | in |  |
| 5 | D2 | VCC | in |  |
| 6 | D3 | VCC | in |  |
| 7 | CEP | V | in | U3.5 U8.1 U20.9 U10.7 U11.7 U17.4 U17.9 LED D4 |
| 8 | GND | GND | power |  |
| 9 | nPE | RST_N_SYNC | in | U2.15 U10.9 U11.9 |
| 10 | CET | B | in | U13.6 |
| 11 | Q3 | QB3 | out |  |
| 12 | Q2 | QB2 | out |  |
| 13 | Q1 | QB1 | out |  |
| 14 | Q0 | QB0 | out |  |
| 15 | TC | TC_B | out | U17.13 |
| 16 | VCC | VCC | power |  |

## U13 · 74HC04

Hex inverter. Inverters.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | A_1 | YW_N | in | U4.11 U14.1 U14.4 |
| 2 | Y_1 | W | out | U6.15 U10.10 |
| 3 | A_2 | YJ_N | in | U4.10 U14.2 U14.9 |
| 4 | Y_2 | J | out | U11.10 |
| 5 | A_3 | YB_N | in | U4.9 U14.5 U14.10 |
| 6 | Y_3 | B | out | U12.10 |
| 7 | GND | GND | power |  |
| 8 | Y_4 | GE | out | U16.5 |
| 9 | A_4 | LT | in | U7.7 LED D2 |
| 10 | Y_5 | NOVF | out | U16.13 |
| 11 | A_5 | OVF | in | U5.9 |
| 12 | Y_6 | EMPTY | out | LED D3 |
| 13 | A_6 | NEMPTY | in | U16.4 U17.12 |
| 14 | VCC | VCC | power |  |

## U14 · 74HC00

Quad 2-input NAND. Price ROM (decoder+NAND) and FSM next-state DONE.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | A_1 | YW_N | in | U4.11 U13.1 U14.4 |
| 2 | B_1 | YJ_N | in | U4.10 U13.3 U14.9 |
| 3 | Y_1 | P0 | out | U6.6 U7.9 |
| 4 | A_2 | YW_N | in | U4.11 U13.1 U14.1 |
| 5 | B_2 | YB_N | in | U4.9 U13.5 U14.10 |
| 6 | Y_2 | P1 | out | U7.11 |
| 7 | GND | GND | power |  |
| 8 | Y_3 | P2 | out | U6.2 U7.14 |
| 9 | A_3 | YJ_N | in | U4.10 U13.3 U14.2 |
| 10 | B_3 | YB_N | in | U4.9 U13.5 U14.5 |
| 11 | Y_4 | D_NEXT | out | U3.12 |
| 12 | A_4 | V_N | in | U3.6 U15.5 |
| 13 | B_4 | M2_N | in | U4.6 |
| 14 | VCC | VCC | power |  |

## U15 · 74HC11

Triple 3-input AND. GO, CLR, CHANGE.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | A_1 | READY | in | U16.6 LED D1 |
| 2 | B_1 | S_BUY | in | U1.7 U2.5 |
| 3 | A_2 | S_CAN | in | U1.10 U2.12 |
| 4 | B_2 | NP_CAN | in | U2.11 |
| 5 | C_2 | V_N | in | U3.6 U14.12 |
| 6 | Y_2 | CLR | out | U4.2 U8.15 U17.5 U17.11 |
| 7 | GND | GND | power |  |
| 8 | Y_3 | CHANGE | out | LED D5 |
| 9 | A_3 | D | in | U3.9 U4.3 U4.15 U17.10 LED D6 |
| 10 | B_3 | GT | in | U7.5 |
| 11 | C_3 | VCC | in |  |
| 12 | Y_1 | GO | out | U3.2 U20.10 |
| 13 | C_1 | NP_BUY | in | U2.6 |
| 14 | VCC | VCC | power |  |

## U16 · 74HC21

Dual 4-input AND. READY, ACCEPT.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | A_1 | IDLE_OK | in | U16.12 U17.8 |
| 2 | B_1 | SEL_OK | in | U4.12 U6.11 |
| 3 | NC | not connected | no internal connection |  |
| 4 | C_1 | NEMPTY | in | U13.13 U17.12 |
| 5 | D_1 | GE | in | U13.8 |
| 6 | Y_1 | READY | out | U15.1 LED D1 |
| 7 | GND | GND | power |  |
| 8 | Y_2 | ACCEPT | out | U17.3 |
| 9 | A_2 | S_INS | in | U1.2 U2.4 |
| 10 | B_2 | NP_INS | in | U2.3 |
| 11 | NC | not connected | no internal connection |  |
| 12 | C_2 | IDLE_OK | in | U16.1 U17.8 |
| 13 | D_2 | NOVF | in | U13.10 |
| 14 | VCC | VCC | power |  |

## U17 · 74HC27

Triple 3-input NOR. NEMPTY, /LD, IDLE_OK.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | A_1 | TC_W | in | U10.15 |
| 2 | B_1 | TC_J | in | U11.15 |
| 3 | A_2 | ACCEPT | in | U16.8 |
| 4 | B_2 | V | in | U3.5 U8.1 U20.9 U10.7 U11.7 U12.7 U17.9 LED D4 |
| 5 | C_2 | CLR | in | U4.2 U8.15 U15.6 U17.11 |
| 6 | Y_2 | LD_N | out | U9.9 |
| 7 | GND | GND | power |  |
| 8 | Y_3 | IDLE_OK | out | U16.1 U16.12 |
| 9 | A_3 | V | in | U3.5 U8.1 U20.9 U10.7 U11.7 U12.7 U17.4 LED D4 |
| 10 | B_3 | D | in | U3.9 U4.3 U4.15 U15.9 LED D6 |
| 11 | C_3 | CLR | in | U4.2 U8.15 U15.6 U17.5 |
| 12 | Y_1 | NEMPTY | out | U13.13 U16.4 |
| 13 | C_1 | TC_B | in | U12.15 |
| 14 | VCC | VCC | power |  |

## U18 · 74HC4511

BCD to 7-segment latch/decoder/driver. Tens digit = CREDIT[3:1]  (value*5 div 10).

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | B | C2 | in | U5.14 U6.14 U7.13 U9.5 |
| 2 | C | C3 | in | U5.12 U6.12 U7.15 U9.6 |
| 3 | nLT | VCC | in |  |
| 4 | nBL | VCC | in |  |
| 5 | LE | GND | in |  |
| 6 | D | GND | in |  |
| 7 | A | C1 | in | U5.3 U6.3 U7.12 U9.4 |
| 8 | GND | GND | power |  |
| 9 | e | T_e | out |  |
| 10 | d | T_d | out |  |
| 11 | c | T_c | out |  |
| 12 | b | T_b | out |  |
| 13 | a | T_a | out |  |
| 14 | g | T_g | out |  |
| 15 | f | T_f | out |  |
| 16 | VCC | VCC | power |  |

## U19 · 74HC4511

BCD to 7-segment latch/decoder/driver. Ones digit = 5 if CREDIT[0] else 0.

| Pin | Name | Net | Dir | Also on this net |
|---:|---|---|---|---|
| 1 | B | GND | in |  |
| 2 | C | C0 | in | U5.5 U6.5 U7.10 U9.3 U19.7 |
| 3 | nLT | VCC | in |  |
| 4 | nBL | VCC | in |  |
| 5 | LE | GND | in |  |
| 6 | D | GND | in |  |
| 7 | A | C0 | in | U5.5 U6.5 U7.10 U9.3 U19.2 |
| 8 | GND | GND | power |  |
| 9 | e | O_e | out |  |
| 10 | d | O_d | out |  |
| 11 | c | O_c | out |  |
| 12 | b | O_b | out |  |
| 13 | a | O_a | out |  |
| 14 | g | O_g | out |  |
| 15 | f | O_f | out |  |
| 16 | VCC | VCC | power |  |

## Net list

| Net | Driven by | Loads |
|---|---|---|
| ACCEPT | U16.8 (Y_2) | U17.3 (A_2) |
| B | U13.6 (Y_3) | U12.10 (CET) |
| BTN_BUY | SB2 | U1.5 (D1) |
| BTN_CAN | SB3 | U1.12 (D2) |
| BTN_INS | SB1 | U1.4 (D0) |
| C0 | U9.3 (Q0) | U5.5 (A0), U6.5 (A0), U7.10 (A0), U19.7 (A), U19.2 (C) |
| C1 | U9.4 (Q1) | U5.3 (A1), U6.3 (A1), U7.12 (A1), U18.7 (A) |
| C2 | U9.5 (Q2) | U5.14 (A2), U6.14 (A2), U7.13 (A2), U18.1 (B) |
| C3 | U9.6 (Q3) | U5.12 (A3), U6.12 (A3), U7.15 (A3), U18.2 (C) |
| CHANGE | U15.8 (Y_3) | LED D5 |
| CLK | U21.3 (NE555 OUT) | U1.9 (CP), U2.9 (CP), U3.3 (CP_1), U3.11 (CP_2), U9.7 (CP), U20.7 (CP), U10.2 (CP), U11.2 (CP), U12.2 (CP) |
| CLR | U15.6 (Y_2) | U4.2 (A0_1), U8.15 (nE), U17.5 (C_2), U17.11 (C_3) |
| D | U3.9 (Q_2) | U4.3 (A1_1), U4.15 (nE_2), U15.9 (A_3), U17.10 (B_3), LED D6 |
| DIFF0 | U6.4 (S0) | U8.3 (I1_1) |
| DIFF1 | U6.1 (S1) | U8.6 (I1_2) |
| DIFF2 | U6.13 (S2) | U8.10 (I1_3) |
| DIFF3 | U6.10 (S3) | U8.13 (I1_4) |
| D_NEXT | U14.11 (Y_4) | U3.12 (D_2) |
| EMPTY | U13.12 (Y_6) | LED D3 |
| EQ | U7.6 (QAEQB) |  |
| GE | U13.8 (Y_4) | U16.5 (D_1) |
| GO | U15.12 (Y_1) | U3.2 (D_1), U20.10 (nE2) |
| GT | U7.5 (QAGTB) | U15.10 (B_3) |
| IDLE_OK | U17.8 (Y_3) | U16.1 (A_1), U16.12 (C_2) |
| J | U13.4 (Y_2) | U11.10 (CET) |
| K10 | SW1-2 | U5.2 (B1) |
| K20 | SW1-3 | U5.15 (B2) |
| K5 | SW1-1 | U5.6 (B0) |
| LD_N | U17.6 (Y_2) | U9.9 (nE1) |
| LT | U7.7 (QALTB) | U13.9 (A_4), LED D2 |
| M2_N | U4.6 (nY2_1) | U14.13 (B_4) |
| NBORROW | U6.9 (COUT) |  |
| NEMPTY | U17.12 (Y_1) | U13.13 (A_6), U16.4 (C_1) |
| NOVF | U13.10 (Y_5) | U16.13 (D_2) |
| NP_BUY | U2.6 (nQ1) | U15.13 (C_1) |
| NP_CAN | U2.11 (nQ2) | U15.4 (B_2) |
| NP_INS | U2.3 (nQ0) | U16.10 (B_2) |
| OVF | U5.9 (COUT) | U13.11 (A_5) |
| O_a | U19.13 (a) |  |
| O_b | U19.12 (b) |  |
| O_c | U19.11 (c) |  |
| O_d | U19.10 (d) |  |
| O_e | U19.9 (e) |  |
| O_f | U19.15 (f) |  |
| O_g | U19.14 (g) |  |
| P0 | U14.3 (Y_1) | U6.6 (B0), U7.9 (B0) |
| P1 | U14.6 (Y_2) | U7.11 (B1) |
| P2 | U14.8 (Y_3) | U6.2 (B1), U7.14 (B2) |
| QB0 | U12.14 (Q0) |  |
| QB1 | U12.13 (Q1) |  |
| QB2 | U12.12 (Q2) |  |
| QB3 | U12.11 (Q3) |  |
| QJ0 | U11.14 (Q0) |  |
| QJ1 | U11.13 (Q1) |  |
| QJ2 | U11.12 (Q2) |  |
| QJ3 | U11.11 (Q3) |  |
| QW0 | U10.14 (Q0) |  |
| QW1 | U10.13 (Q1) |  |
| QW2 | U10.12 (Q2) |  |
| QW3 | U10.11 (Q3) |  |
| READY | U16.6 (Y_1) | U15.1 (A_1), LED D1 |
| RESET_N | SB4 | U1.1 (nMR), U2.1 (nMR), U3.1 (nRD_1), U3.13 (nRD_2) |
| RST_N_SYNC | U2.15 (Q3) | U10.9 (nPE), U11.9 (nPE), U12.9 (nPE) |
| RST_S1 | U1.15 (Q3) | U2.13 (D3) |
| RST_SYNC | U2.14 (nQ3) | U9.15 (MR), U20.15 (MR) |
| SEL0 | SW1-5 | U20.14 (D0) |
| SEL1 | SW1-4 | U20.13 (D1) |
| SEL_OK | U4.12 (nY0_2) | U6.11 (B3), U16.2 (B_1) |
| SL0 | U20.3 (Q0) | U4.14 (A0_2) |
| SL1 | U20.4 (Q1) | U4.13 (A1_2) |
| SUM0 | U5.4 (S0) | U8.2 (I0_1) |
| SUM1 | U5.1 (S1) | U8.5 (I0_2) |
| SUM2 | U5.13 (S2) | U8.11 (I0_3) |
| SUM3 | U5.10 (S3) | U8.14 (I0_4) |
| S_BUY | U1.7 (Q1) | U2.5 (D1), U15.2 (B_1) |
| S_CAN | U1.10 (Q2) | U2.12 (D2), U15.3 (A_2) |
| S_INS | U1.2 (Q0) | U2.4 (D0), U16.9 (A_2) |
| TC_B | U12.15 (TC) | U17.13 (C_1) |
| TC_J | U11.15 (TC) | U17.2 (B_1) |
| TC_W | U10.15 (TC) | U17.1 (A_1) |
| T_a | U18.13 (a) |  |
| T_b | U18.12 (b) |  |
| T_c | U18.11 (c) |  |
| T_d | U18.10 (d) |  |
| T_e | U18.9 (e) |  |
| T_f | U18.15 (f) |  |
| T_g | U18.14 (g) |  |
| V | U3.5 (Q_1) | U8.1 (S), U20.9 (nE1), U10.7 (CEP), U11.7 (CEP), U12.7 (CEP), U17.4 (B_2), U17.9 (A_3), LED D4 |
| V_N | U3.6 (nQ_1) | U14.12 (A_4), U15.5 (C_2) |
| W | U13.2 (Y_1) | U6.15 (B2), U10.10 (CET) |
| Y0 | U8.4 (Y_1) | U9.14 (D0) |
| Y1 | U8.7 (Y_2) | U9.13 (D1) |
| Y2 | U8.9 (Y_3) | U9.12 (D2) |
| Y3 | U8.12 (Y_4) | U9.11 (D3) |
| YB_N | U4.9 (nY3_2) | U13.5 (A_3), U14.5 (B_2), U14.10 (B_3) |
| YJ_N | U4.10 (nY2_2) | U13.3 (A_2), U14.2 (B_1), U14.9 (A_3) |
| YW_N | U4.11 (nY1_2) | U13.1 (A_1), U14.1 (A_1), U14.4 (A_2) |

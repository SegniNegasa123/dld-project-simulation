# Mutation Testing Report

Mutants: **384**  |  killed by simulation: **347**  |  survived: **37**

Survivors proven **formally equivalent** to the correct circuit (undetectable by ANY test, e.g. swapping the two inputs of an AND gate): **37**

Real test holes: **0**

**Mutation score = killed / non-equivalent = 347 / 347 = 100.0 %**

Fault model: stuck-at-0 and stuck-at-1 on every chip input pin, and swap of every pair of physically adjacent input pins (a wire placed one hole off on the breadboard).


## Equivalent mutants (formally proven harmless)

- U4(74HC139) pins 1<->2 (nE_1=GND / A0_1=CLR) swapped
- U5(74HC283) pins 2<->3 (B1=K10 / A1=C1) swapped
- U5(74HC283) pins 5<->6 (A0=C0 / B0=K5) swapped
- U5(74HC283) pins 6<->7 (B0=K5 / CIN=GND) swapped
- U5(74HC283) pins 11<->12 (B3=GND / A3=C3) swapped
- U5(74HC283) pins 14<->15 (A2=C2 / B2=K20) swapped
- U6(74HC283) pin 11 B3=SEL_OK stuck-at-1
- U6(74HC283) pins 2<->3 (B1=P2 / A1=C1) swapped
- U6(74HC283) pins 5<->6 (A0=C0 / B0=P0) swapped
- U6(74HC283) pins 6<->7 (B0=P0 / CIN=GND) swapped
- U6(74HC283) pins 11<->12 (B3=SEL_OK / A3=C3) swapped
- U6(74HC283) pins 14<->15 (A2=C2 / B2=W) swapped
- U7(74HC85) pin 2 IALTB=GND stuck-at-1
- U7(74HC85) pin 4 IAGTB=GND stuck-at-1
- U9(74HC173) pins 9<->10 (nE1=LD_N / nE2=GND) swapped
- U20(74HC173) pin 9 nE1=V stuck-at-0
- U20(74HC173) pin 12 D2=GND stuck-at-1
- U20(74HC173) pin 11 D3=GND stuck-at-1
- U20(74HC173) pins 9<->10 (nE1=V / nE2=GO) swapped
- U14(74HC00) pins 1<->2 (A_1=YW_N / B_1=YJ_N) swapped
- U14(74HC00) pins 4<->5 (A_2=YW_N / B_2=YB_N) swapped
- U14(74HC00) pins 9<->10 (A_3=YJ_N / B_3=YB_N) swapped
- U14(74HC00) pins 12<->13 (A_4=V_N / B_4=M2_N) swapped
- U15(74HC11) pins 1<->2 (A_1=READY / B_1=S_BUY) swapped
- U15(74HC11) pins 3<->4 (A_2=S_CAN / B_2=NP_CAN) swapped
- U15(74HC11) pins 4<->5 (B_2=NP_CAN / C_2=V_N) swapped
- U15(74HC11) pins 9<->10 (A_3=D / B_3=GT) swapped
- U15(74HC11) pins 10<->11 (B_3=GT / C_3=VCC) swapped
- U16(74HC21) pins 1<->2 (A_1=IDLE_OK / B_1=SEL_OK) swapped
- U16(74HC21) pins 4<->5 (C_1=NEMPTY / D_1=GE) swapped
- U16(74HC21) pins 9<->10 (A_2=S_INS / B_2=NP_INS) swapped
- U16(74HC21) pins 12<->13 (C_2=IDLE_OK / D_2=NOVF) swapped
- U17(74HC27) pins 1<->2 (A_1=TC_W / B_1=TC_J) swapped
- U17(74HC27) pins 3<->4 (A_2=ACCEPT / B_2=V) swapped
- U17(74HC27) pins 4<->5 (B_2=V / C_2=CLR) swapped
- U17(74HC27) pins 9<->10 (A_3=V / B_3=D) swapped
- U17(74HC27) pins 10<->11 (B_3=D / C_3=CLR) swapped

## Sample of killed mutants (first error reported)

- U1(74HC175) pin 1 nMR=RESET_N stuck-at-0 -> `** ERROR @8500000: LOCKSTEP INSUFFICIENT LED`
- U2(74HC175) pin 1 nMR=RESET_N stuck-at-0 -> `** ERROR @8500000: LOCKSTEP INSUFFICIENT LED`
- U2(74HC175) pins 12<->13 (D2=S_CAN / D3=RST_S1) swapped -> `** ERROR @8500000: LOCKSTEP INSUFFICIENT LED`
- U3(74HC74) pin 12 D_2=D_NEXT stuck-at-0 -> `** ERROR @31500000: LOCKSTEP DONE state`
- U4(74HC139) pin 15 nE_2=D stuck-at-0 -> `** ERROR @31500000: LOCKSTEP INSUFFICIENT LED`
- U5(74HC283) pin 14 A2=C2 stuck-at-0 -> `** ERROR @58500000: LOCKSTEP credit`
- U6(74HC283) pin 5 A0=C0 stuck-at-1 -> `** ERROR @67500000: LOCKSTEP credit`
- U6(74HC283) pin 11 B3=SEL_OK stuck-at-0 -> `** ERROR @31500000: LOCKSTEP credit`
- U7(74HC85) pin 11 B1=P1 stuck-at-1 -> `** ERROR @2500000: LOCKSTEP INSUFFICIENT LED`
- U8(74HC157) pin 1 S=V stuck-at-0 -> `** ERROR @31500000: LOCKSTEP credit`
- U8(74HC157) pin 11 I0_3=SUM2 stuck-at-1 -> `** ERROR @13500000: LOCKSTEP credit`
- U9(74HC173) pin 7 CP=CLK stuck-at-0 -> `** ERROR @13500000: LOCKSTEP credit`
- U9(74HC173) pin 12 D2=Y2 stuck-at-0 -> `** ERROR @49500000: LOCKSTEP credit`
- U20(74HC173) pin 9 nE1=V stuck-at-1 -> `** ERROR @8500000: LOCKSTEP INSUFFICIENT LED`
- U10(74HC161) pin 2 CP=CLK stuck-at-0 -> `** ERROR @2500000: LOCKSTEP Water stock`
- U10(74HC161) pins 1<->2 (nMR=VCC / CP=CLK) swapped -> `** ERROR @2500000: LOCKSTEP Water stock`
- U11(74HC161) pin 7 CEP=V stuck-at-1 -> `** ERROR @45500000: LOCKSTEP Juice stock`
- U12(74HC161) pin 2 CP=CLK stuck-at-1 -> `** ERROR @2500000: LOCKSTEP Biscuit stock`
- U12(74HC161) pins 2<->3 (CP=CLK / D0=VCC) swapped -> `** ERROR @2500000: LOCKSTEP Biscuit stock`
- U13(74HC04) pin 11 A_5=OVF stuck-at-0 -> `** ERROR @255500000: LOCKSTEP ACCEPT strobe`
- U14(74HC00) pin 9 A_3=YJ_N stuck-at-1 -> `** ERROR @49500000: LOCKSTEP READY LED`
- U15(74HC11) pin 3 A_2=S_CAN stuck-at-0 -> `** ERROR @37500000: LOCKSTEP CLR strobe`
- U16(74HC21) pin 1 A_1=IDLE_OK stuck-at-1 -> `** ERROR @30500000: LOCKSTEP READY LED`
- U16(74HC21) pin 13 D_2=NOVF stuck-at-0 -> `** ERROR @12500000: LOCKSTEP ACCEPT strobe`
- U17(74HC27) pin 5 C_2=CLR stuck-at-1 -> `** ERROR @10500000: LOCKSTEP credit`
- U18(74HC4511) pin 2 C=C3 stuck-at-1 -> `** ERROR @2500000: LOCKSTEP tens display`
- U19(74HC4511) pin 2 C=C0 stuck-at-1 -> `** ERROR @2500000: LOCKSTEP ones display`

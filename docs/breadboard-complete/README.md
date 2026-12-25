# Complete vending controller on two breadboards (team kit + a few parts)

Coins and the item choice are remembered, CANCEL clears everything, VEND lights only for a chosen and paid item, CHANGE lights when change is due, and three LEDs show the change amount (5, 10, 20; 15 = 5 + 10). Every picture comes from one wiring list. That list is checked by a simulator that knows the electrical limits of each chip family (CD4000, 74HC, 74LS) and runs every item and coin combination in both orders.

## Bill of materials

| Ref | Part | Qty | From the kit | Buy |
|---|---|---|---|---|
| U1, U3 | CD4013BE dual D flip-flop | 2 | 1 (HCF4013BE) | 1 |
| U2 | CD4027BE dual JK flip-flop | 1 | 1 | – |
| U4 | SN74LS32N quad OR | 1 | 1 | – |
| U5, U6, U7 | 74HC08 quad AND | 3 | 1 | 2 |
| U8, U9 | SN74LS283N 4-bit adder | 2 | 2 (of 3) | – |
| SW1–SW7 | Push button | 7 | 6 | 1 |
| | 10 kΩ resistor | 12 | 6 | 6 |
| | 1 kΩ resistor | 5 | 0 | 5 |
| | 330 Ω resistor | 1 | 6 | – |
| | Green LED | 6 | 6 | – |
| | 104 capacitor (0.1 µF) | 9 | 0 | 9 |
| | 103 capacitor (0.01 µF) | 1 | 3 | – |
| | 830-point breadboard | 2 | 2 | – |
| | Regulated 5 V supply, about 110 jumper wires | | ✓ | |

Not used: CD4069UBE, CD4511BCN and the third SN74LS283N.

## How to use it

1. Switch on and press **CANCEL** (SW7) once, so every memory starts empty.
2. Press **one** item: SW1 Water 15, SW2 Juice 25, SW3 Biscuit 30.
3. Press coins: SW4 = 5, SW5 = 10, SW6 = 20. Each coin counts once, so the credit is 5 to 35.
4. Read the LEDs: **VEND**, **CHANGE**, and the change amount on **5 / 10 / 20**.
5. Press CANCEL for the next customer. To change the item, press CANCEL first.

## How it works

- **Memory:** each button sets one flip-flop (SET input). CANCEL drives all RESET inputs. U1 = coin 5, coin 10; U2 = coin 20, Water; U3 = Juice, Biscuit.
- **Price without gates:** the item memories are used directly as NOT price: Biscuit = bit 0, Juice = bit 1, Water = bit 2, and ANY (74LS32: Water OR Juice OR Biscuit) = bit 3. With no item the price is 15 × 5, which no credit can reach, so VEND stays off.
- **U8** adds credit + NOT price + 1: its carry is **VEND** (credit ≥ price) and its sum is the **change** (credit − price).
- **U9** adds the same with carry-in 0: its carry is **CHANGE** (credit > price).
- **U6** shows the change amount only when VEND is on; U6 and U7 drive the LEDs.
- **Mixing chip families safely:** CD4000 flip-flop outputs reach the LS283s only through the 74LS32 or 74HC08 copy gates; LS outputs that feed 74HC08 inputs have 10 kΩ pull-ups; LEDs hang on 74HC08 outputs through 1 kΩ.

## How to read the pictures

- The board with the **blue frame and WORK HERE** tag is the one you work on.
- Holes: `board 1 d21` = breadboard 1, row d, column 21. Bright numbered parts are new; faded ones were added earlier.
- Chip notches face LEFT. '+ rail' means the row next to the **red** line of your board.

## Before you start

- Check every chip's marking before pushing it in; U5–U7 are 74HC08, U8–U9 are 74LS283.
- Bridge any power rail that has a gap in the middle.
- Tactile buttons: the legs across the centre gap are the always-connected pair. If a flip-flop sets itself without a press, turn that button a quarter turn.
- After step 10, switch on briefly: no chip may get warm. If one does, switch off and check its notch and power wires.

## Step 1. Both breadboards · Prepare the breadboards and power rails

Put breadboard 2 directly below breadboard 1. Join the top and bottom rails of each board, join the two boards, then connect the regulated 5 V supply to the bottom rails of breadboard 2. On YOUR board, '+' is the row next to the red line. Keep the supply off until step 10.

![Step 1](step-01.png)

## Step 2. Breadboard 1 · Place the four chips of breadboard 1

U1 CD4013, U2 CD4027, U3 CD4013 (the memory) and U4 74LS32. Notch on the LEFT, pin 1 bottom-left, across the centre gap. Put a 104 capacitor between the top + and − rails just left of each chip.

![Step 2](step-02.png)

## Step 3. Breadboard 1 · Power the chips of breadboard 1 and add the POWER LED

Red wires to the + rail, black wires to the − rail. The POWER LED (long leg up) shows the board has 5 V.

![Step 3](step-03.png)

## Step 4. Breadboard 1 · Tie the unused flip-flop inputs of U1 and U3 to ground

The CD4013 clock and D inputs are not used (the buttons use SET and RESET). CMOS inputs must never float, so each goes to the − rail.

![Step 4](step-04.png)

## Step 5. Breadboard 1 · Tie the unused inputs of U2 and U4 to ground

The CD4027 J, K and clock inputs go to ground. On the 74LS32, gates 3 and 4 are used as plain copies: their second inputs go to ground.

![Step 5](step-05.png)

## Step 6. Breadboard 1 · Add the three item buttons

Each button gets 5 V on its left leg; the right leg is the output with a 10 kΩ resistor to ground (0 when released, 1 when pressed). These outputs feed CMOS inputs, so 10 kΩ is right here.

![Step 6](step-06.png)

## Step 7. Breadboard 1 · Add the three coin buttons

Wired exactly like the item buttons.

![Step 7](step-07.png)

## Step 8. Breadboard 1 · Add the CANCEL button and the power-on capacitor

CANCEL is wired like the others. The 103 capacitor from 5 V to its output gives a short CANCEL pulse every time the power is switched on. A slow supply can make that pulse too short, so also press CANCEL once after switching on.

![Step 8](step-08.png)

## Step 9. Breadboard 1 · Wire each button to the SET input of its flip-flop

Pressing a button sets its flip-flop to 1, and it stays 1 after you let go. That is the memory.

![Step 9](step-09.png)

## Step 10. Breadboard 1 · Wire CANCEL to all six RESET inputs

One chain of brown wires links CANCEL to every RESET pin. Then switch the power on: the POWER LED lights and no chip should get warm. Switch off again before going on.

![Step 10](step-10.png)

## Step 11. Breadboard 1 · Wire the 74LS32: ANY item, and copies of coin 5 and coin 10

Gates 1 and 2 make ANY = Water OR Juice OR Biscuit. Gates 3 and 4 copy coin 5 and coin 10: a flip-flop output is too weak to drive the LS283 adders directly, the 74LS32 is strong enough.

![Step 11](step-11.png)

## Step 12. Breadboard 2 · Place the five chips of breadboard 2

U5, U6, U7 are 74HC08, U8 and U9 are 74LS283. Notch LEFT. A 104 capacitor between the top rails left of each chip.

![Step 12](step-12.png)

## Step 13. Breadboard 2 · Power the chips of breadboard 2

Same as on board 1.

![Step 13](step-13.png)

## Step 14. Breadboard 2 · Make the copy gates of U5, U6 and U7

A 74HC08 gate with one input at 5 V simply copies its other input, with a strong output. U5 copies the three item signals and coin 20; U6 and U7 gate 1 drive the VEND and CHANGE LEDs.

![Step 14](step-14.png)

## Step 15. Breadboard 2 · Tie the fixed inputs of U7, U8 and U9

U7's three spare gates go to ground. The carry-in is the only difference between the adders: U8 (VEND and change amount) gets 5 V, U9 (CHANGE) gets ground. A4 is 0 on both.

![Step 15](step-15.png)

## Step 16. Both breadboards · Run the signal wires from breadboard 1 to breadboard 2

Seven wires go down to board 2: the three item memories and coin 20 to the U5 copy gates, and the 74LS32 outputs (ANY, coin 5, coin 10) straight to the U8 adder.

![Step 16](step-16.png)

## Step 17. Breadboard 2 · Wire the U5 copy gates to the U8 adder

The item copies become NOT price: Water to B3, Juice to B2, Biscuit to B1. Coin 20 goes to A3.

![Step 17](step-17.png)

## Step 18. Breadboard 2 · Copy all seven inputs from U8 to U9

U9 gets exactly the same A and B inputs as U8: one short wire per pin, same pin number.

![Step 18](step-18.png)

## Step 19. Breadboard 2 · Add the five pull-up resistors

An LS output's '1' is too low for a 74HC08 input. A 10 kΩ resistor from each of these outputs to 5 V lifts it.

![Step 19](step-19.png)

## Step 20. Breadboard 2 · Wire the adder outputs to the LED gates

VEND (U8 pin 9) goes to U6 gate 1 and also enables the three change-amount gates, so the amount only shows when the item is paid for. CHANGE (U9 pin 9) goes to U7 gate 1.

![Step 20](step-20.png)

## Step 21. Breadboard 2 · Add the five output LEDs and test

Each LED: long leg (+) in row e toward the gate wire, short leg in row f, 1 kΩ from row j to the − rail. Switch on and do the final test.

![Step 21](step-21.png)

## Final test

Press CANCEL before each row.

| Press | VEND | CHANGE | 5 | 10 | 20 |
|---|---|---|---|---|---|
| nothing | off | off | off | off | off |
| all three coins, no item | off | off | off | off | off |
| Water, coin 10 | off | off | off | off | off |
| Water, coin 5 + coin 10 | on | off | off | off | off |
| Water, coin 20 | on | on | on | off | off |
| Water, all three coins (35) | on | on | off | off | on |
| Juice, coin 5 + coin 20 | on | off | off | off | off |
| Juice, coin 10 + coin 20 | on | on | on | off | off |
| Juice, all three coins | on | on | off | on | off |
| Biscuit, coin 5 + coin 20 | off | off | off | off | off |
| Biscuit, coin 10 + coin 20 | on | off | off | off | off |
| Biscuit, all three coins | on | on | on | off | off |

## If something does not work

- **A chip gets warm:** switch off at once. Notch direction, then its pin VCC and GND wires.
- **Nothing reacts:** POWER LED on? Then check the CANCEL chain is not stuck high (the CANCEL line should read 0 V).
- **A button does nothing:** measure its flip-flop's Q pin: 0 V after CANCEL, about 5 V after the press.
- **VEND wrong:** measure U8's inputs against the 'How it works' table (an LS input at 0 must read below 0.8 V).
- **LED never lights:** turn it round (long leg toward row e).

## Complete wiring list

| Step | # | Connection | From | To |
|---|---|---|---|---|
| 1 | 1 | Join the two + rails of board 1 | board 1 top + rail | board 1 bottom + rail |
| 1 | 2 | Join the two − rails of board 1 | board 1 top − rail | board 1 bottom − rail |
| 1 | 3 | Join the two + rails of board 2 | board 2 top + rail | board 2 bottom + rail |
| 1 | 4 | Join the two − rails of board 2 | board 2 top − rail | board 2 bottom − rail |
| 1 | 5 | Board 1 bottom + rail to board 2 top + rail | board 1 bottom + rail | board 2 top + rail |
| 1 | 6 | Board 1 bottom − rail to board 2 top − rail | board 1 bottom − rail | board 2 top − rail |
| 2 | 1 | 104 (0.1 µF) next to U1 | board 1 top + rail | board 1 top − rail |
| 2 | 2 | 104 (0.1 µF) next to U2 | board 1 top + rail | board 1 top − rail |
| 2 | 3 | 104 (0.1 µF) next to U3 | board 1 top + rail | board 1 top − rail |
| 2 | 4 | 104 (0.1 µF) next to U4 | board 1 top + rail | board 1 top − rail |
| 3 | 1 | U1 (CD4013) pin 14 (VCC) to 5 V | board 1 top + rail | board 1 a27 |
| 3 | 2 | U1 (CD4013) pin 7 (GND) to ground | board 1 j33 | board 1 bottom − rail |
| 3 | 3 | U2 (CD4027) pin 16 (VCC) to 5 V | board 1 top + rail | board 1 a36 |
| 3 | 4 | U2 (CD4027) pin 8 (GND) to ground | board 1 j43 | board 1 bottom − rail |
| 3 | 5 | U3 (CD4013) pin 14 (VCC) to 5 V | board 1 top + rail | board 1 a46 |
| 3 | 6 | U3 (CD4013) pin 7 (GND) to ground | board 1 j52 | board 1 bottom − rail |
| 3 | 7 | U4 (74LS32) pin 14 (VCC) to 5 V | board 1 top + rail | board 1 a55 |
| 3 | 8 | U4 (74LS32) pin 7 (GND) to ground | board 1 j61 | board 1 bottom − rail |
| 3 | 9 | 5 V to the POWER LED | board 1 top + rail | board 1 a25 |
| 3 | 10 | POWER LED: long leg e25, short leg f25 | board 1 e25 | board 1 f25 |
| 3 | 11 | POWER LED 330 Ω to ground | board 1 j25 | board 1 bottom − rail |
| 4 | 1 | U1 (CD4013) pin 3 (CLK) to ground | board 1 j29 | board 1 bottom − rail |
| 4 | 2 | U1 (CD4013) pin 5 (D) to ground | board 1 j31 | board 1 bottom − rail |
| 4 | 3 | U1 (CD4013) pin 11 (CLK) to ground | board 1 a30 | board 1 top − rail |
| 4 | 4 | U1 (CD4013) pin 9 (D) to ground | board 1 a32 | board 1 top − rail |
| 4 | 5 | U3 (CD4013) pin 3 (CLK) to ground | board 1 j48 | board 1 bottom − rail |
| 4 | 6 | U3 (CD4013) pin 5 (D) to ground | board 1 j50 | board 1 bottom − rail |
| 4 | 7 | U3 (CD4013) pin 11 (CLK) to ground | board 1 a49 | board 1 top − rail |
| 4 | 8 | U3 (CD4013) pin 9 (D) to ground | board 1 a51 | board 1 top − rail |
| 5 | 1 | U2 (CD4027) pin 13 (CLK1) to ground | board 1 a39 | board 1 top − rail |
| 5 | 2 | U2 (CD4027) pin 10 (J1) to ground | board 1 a42 | board 1 top − rail |
| 5 | 3 | U2 (CD4027) pin 11 (K1) to ground | board 1 a41 | board 1 top − rail |
| 5 | 4 | U2 (CD4027) pin 3 (CLK2) to ground | board 1 j38 | board 1 bottom − rail |
| 5 | 5 | U2 (CD4027) pin 6 (J2) to ground | board 1 j41 | board 1 bottom − rail |
| 5 | 6 | U2 (CD4027) pin 5 (K2) to ground | board 1 j40 | board 1 bottom − rail |
| 5 | 7 | U4 (74LS32) pin 10 (3B) to ground | board 1 a59 | board 1 top − rail |
| 5 | 8 | U4 (74LS32) pin 13 (4B) to ground | board 1 a56 | board 1 top − rail |
| 6 | 1 | SW1 push button (WATER) | board 1 e3, e5 | board 1 f3, f5 |
| 6 | 2 | SW1 WATER: 5 V to the left leg | board 1 top + rail | board 1 a3 |
| 6 | 3 | SW1: 10 kΩ pull-down, right leg to ground | board 1 a5 | board 1 top − rail |
| 6 | 4 | SW2 push button (JUICE) | board 1 e6, e8 | board 1 f6, f8 |
| 6 | 5 | SW2 JUICE: 5 V to the left leg | board 1 top + rail | board 1 a6 |
| 6 | 6 | SW2: 10 kΩ pull-down, right leg to ground | board 1 a8 | board 1 top − rail |
| 6 | 7 | SW3 push button (BISCUIT) | board 1 e9, e11 | board 1 f9, f11 |
| 6 | 8 | SW3 BISCUIT: 5 V to the left leg | board 1 top + rail | board 1 a9 |
| 6 | 9 | SW3: 10 kΩ pull-down, right leg to ground | board 1 a11 | board 1 top − rail |
| 7 | 1 | SW4 push button (COIN 5) | board 1 e12, e14 | board 1 f12, f14 |
| 7 | 2 | SW4 COIN 5: 5 V to the left leg | board 1 top + rail | board 1 a12 |
| 7 | 3 | SW4: 10 kΩ pull-down, right leg to ground | board 1 a14 | board 1 top − rail |
| 7 | 4 | SW5 push button (COIN 10) | board 1 e15, e17 | board 1 f15, f17 |
| 7 | 5 | SW5 COIN 10: 5 V to the left leg | board 1 top + rail | board 1 a15 |
| 7 | 6 | SW5: 10 kΩ pull-down, right leg to ground | board 1 a17 | board 1 top − rail |
| 7 | 7 | SW6 push button (COIN 20) | board 1 e18, e20 | board 1 f18, f20 |
| 7 | 8 | SW6 COIN 20: 5 V to the left leg | board 1 top + rail | board 1 a18 |
| 7 | 9 | SW6: 10 kΩ pull-down, right leg to ground | board 1 a20 | board 1 top − rail |
| 8 | 1 | SW7 push button (CANCEL) | board 1 e21, e23 | board 1 f21, f23 |
| 8 | 2 | SW7 CANCEL: 5 V to the left leg | board 1 top + rail | board 1 a21 |
| 8 | 3 | SW7: 10 kΩ pull-down, right leg to ground | board 1 a23 | board 1 top − rail |
| 8 | 4 | 103 (0.01 µF) from 5 V to the CANCEL line: clears the memory at power-on | board 1 top + rail | board 1 b23 |
| 9 | 1 | SW1 WATER to U2 (CD4027) pin 7 (SET2, Water) | board 1 d5 | board 1 g42 |
| 9 | 2 | SW2 JUICE to U3 (CD4013) pin 6 (SET1, Juice) | board 1 d8 | board 1 g51 |
| 9 | 3 | SW3 BISCUIT to U3 (CD4013) pin 8 (SET2, Biscuit) | board 1 d11 | board 1 d52 |
| 9 | 4 | SW4 COIN 5 to U1 (CD4013) pin 6 (SET1, coin 5) | board 1 d14 | board 1 g32 |
| 9 | 5 | SW5 COIN 10 to U1 (CD4013) pin 8 (SET2, coin 10) | board 1 d17 | board 1 d33 |
| 9 | 6 | SW6 COIN 20 to U2 (CD4027) pin 9 (SET1, coin 20) | board 1 d20 | board 1 d43 |
| 10 | 1 | CANCEL to U1 pin 4 (R1) | board 1 d23 | board 1 g30 |
| 10 | 2 | U1 pin 4 (R1) to U1 pin 10 (R2) | board 1 h30 | board 1 d31 |
| 10 | 3 | U1 pin 10 (R2) to U2 pin 4 (R2) | board 1 c31 | board 1 g39 |
| 10 | 4 | U2 pin 4 (R2) to U2 pin 12 (R1) | board 1 h39 | board 1 d40 |
| 10 | 5 | U2 pin 12 (R1) to U3 pin 4 (R1) | board 1 c40 | board 1 g49 |
| 10 | 6 | U3 pin 4 (R1) to U3 pin 10 (R2) | board 1 h49 | board 1 d50 |
| 11 | 1 | U2 pin 1 (Q Water) to U4 pin 1 (1A) | board 1 g36 | board 1 g55 |
| 11 | 2 | U3 pin 1 (Q Juice) to U4 pin 2 (1B) | board 1 g46 | board 1 g56 |
| 11 | 3 | U4 pin 3 (1Y) to U4 pin 4 (2A) | board 1 g57 | board 1 g58 |
| 11 | 4 | U3 pin 13 (Q Biscuit) to U4 pin 5 (2B) | board 1 d47 | board 1 g59 |
| 11 | 5 | U1 pin 1 (Q coin 5) to U4 pin 9 (3A) | board 1 g27 | board 1 d60 |
| 11 | 6 | U1 pin 13 (Q coin 10) to U4 pin 12 (4A) | board 1 d28 | board 1 d57 |
| 12 | 1 | 104 (0.1 µF) next to U5 | board 2 top + rail | board 2 top − rail |
| 12 | 2 | 104 (0.1 µF) next to U6 | board 2 top + rail | board 2 top − rail |
| 12 | 3 | 104 (0.1 µF) next to U7 | board 2 top + rail | board 2 top − rail |
| 12 | 4 | 104 (0.1 µF) next to U8 | board 2 top + rail | board 2 top − rail |
| 12 | 5 | 104 (0.1 µF) next to U9 | board 2 top + rail | board 2 top − rail |
| 13 | 1 | U5 (74HC08) pin 14 (VCC) to 5 V | board 2 top + rail | board 2 a4 |
| 13 | 2 | U5 (74HC08) pin 7 (GND) to ground | board 2 j10 | board 2 bottom − rail |
| 13 | 3 | U6 (74HC08) pin 14 (VCC) to 5 V | board 2 top + rail | board 2 a13 |
| 13 | 4 | U6 (74HC08) pin 7 (GND) to ground | board 2 j19 | board 2 bottom − rail |
| 13 | 5 | U7 (74HC08) pin 14 (VCC) to 5 V | board 2 top + rail | board 2 a22 |
| 13 | 6 | U7 (74HC08) pin 7 (GND) to ground | board 2 j28 | board 2 bottom − rail |
| 13 | 7 | U8 (74LS283) pin 16 (VCC) to 5 V | board 2 top + rail | board 2 a31 |
| 13 | 8 | U8 (74LS283) pin 8 (GND) to ground | board 2 j38 | board 2 bottom − rail |
| 13 | 9 | U9 (74LS283) pin 16 (VCC) to 5 V | board 2 top + rail | board 2 a41 |
| 13 | 10 | U9 (74LS283) pin 8 (GND) to ground | board 2 j48 | board 2 bottom − rail |
| 14 | 1 | U5 (74HC08) pin 2 to 5 V | board 2 j5 | board 2 bottom + rail |
| 14 | 2 | U5 (74HC08) pin 5 to 5 V | board 2 j8 | board 2 bottom + rail |
| 14 | 3 | U5 (74HC08) pin 10 to 5 V | board 2 a8 | board 2 top + rail |
| 14 | 4 | U5 (74HC08) pin 13 to 5 V | board 2 a5 | board 2 top + rail |
| 14 | 5 | U6 (74HC08) pin 2 (1B) to 5 V | board 2 j14 | board 2 bottom + rail |
| 14 | 6 | U7 (74HC08) pin 2 (1B) to 5 V | board 2 j23 | board 2 bottom + rail |
| 15 | 1 | U7 (74HC08) pin 4 (unused) to ground | board 2 j25 | board 2 bottom − rail |
| 15 | 2 | U7 (74HC08) pin 5 (unused) to ground | board 2 j26 | board 2 bottom − rail |
| 15 | 3 | U7 (74HC08) pin 9 (unused) to ground | board 2 a27 | board 2 top − rail |
| 15 | 4 | U7 (74HC08) pin 10 (unused) to ground | board 2 a26 | board 2 top − rail |
| 15 | 5 | U7 (74HC08) pin 12 (unused) to ground | board 2 a24 | board 2 top − rail |
| 15 | 6 | U7 (74HC08) pin 13 (unused) to ground | board 2 a23 | board 2 top − rail |
| 15 | 7 | U8 (74LS283) pin 7 (carry in) to 5 V | board 2 j37 | board 2 bottom + rail |
| 15 | 8 | U8 pin 12 (A4) to ground | board 2 a35 | board 2 top − rail |
| 15 | 9 | U9 (74LS283) pin 7 (carry in) to ground | board 2 j47 | board 2 bottom − rail |
| 15 | 10 | U9 pin 12 (A4) to ground | board 2 a45 | board 2 top − rail |
| 16 | 1 | U2 pin 1 (Q Water) to U5 pin 1 | board 1 h36 | board 2 g4 |
| 16 | 2 | U3 pin 1 (Q Juice) to U5 pin 4 | board 1 h46 | board 2 g7 |
| 16 | 3 | U3 pin 13 (Q Biscuit) to U5 pin 9 | board 1 c47 | board 2 d9 |
| 16 | 4 | U2 pin 15 (Q coin 20) to U5 pin 12 | board 1 d37 | board 2 d6 |
| 16 | 5 | U4 pin 6 (ANY) to U8 pin 11 (B4) | board 1 g60 | board 2 d36 |
| 16 | 6 | U4 pin 8 (coin 5) to U8 pin 5 (A1) | board 1 d61 | board 2 g35 |
| 16 | 7 | U4 pin 11 (coin 10) to U8 pin 3 (A2) | board 1 d58 | board 2 g33 |
| 17 | 1 | U5 pin 3 (Water) to U8 pin 15 (B3) | board 2 g6 | board 2 d32 |
| 17 | 2 | U5 pin 6 (Juice) to U8 pin 2 (B2) | board 2 g9 | board 2 g32 |
| 17 | 3 | U5 pin 8 (Biscuit) to U8 pin 6 (B1) | board 2 d10 | board 2 g36 |
| 17 | 4 | U5 pin 11 (coin 20) to U8 pin 14 (A3) | board 2 d7 | board 2 d33 |
| 18 | 1 | U8 pin 5 (A1) to U9 pin 5 | board 2 h35 | board 2 g45 |
| 18 | 2 | U8 pin 3 (A2) to U9 pin 3 | board 2 h33 | board 2 g43 |
| 18 | 3 | U8 pin 14 (A3) to U9 pin 14 | board 2 c33 | board 2 d43 |
| 18 | 4 | U8 pin 6 (B1) to U9 pin 6 | board 2 h36 | board 2 g46 |
| 18 | 5 | U8 pin 2 (B2) to U9 pin 2 | board 2 h32 | board 2 g42 |
| 18 | 6 | U8 pin 15 (B3) to U9 pin 15 | board 2 c32 | board 2 d42 |
| 18 | 7 | U8 pin 11 (B4) to U9 pin 11 | board 2 c36 | board 2 d46 |
| 19 | 1 | 10 kΩ pull-up on U8 pin 9 (VEND) | board 2 a38 | board 2 top + rail |
| 19 | 2 | 10 kΩ pull-up on U8 pin 4 (change bit 5) | board 2 j34 | board 2 bottom + rail |
| 19 | 3 | 10 kΩ pull-up on U8 pin 1 (change bit 10) | board 2 j31 | board 2 bottom + rail |
| 19 | 4 | 10 kΩ pull-up on U8 pin 13 (change bit 20) | board 2 a34 | board 2 top + rail |
| 19 | 5 | 10 kΩ pull-up on U9 pin 9 (CHANGE) | board 2 a48 | board 2 top + rail |
| 20 | 1 | U8 pin 9 (VEND) to U6 pin 1 | board 2 d38 | board 2 g13 |
| 20 | 2 | U6 pin 1 to U6 pin 5 | board 2 h13 | board 2 g17 |
| 20 | 3 | U6 pin 5 to U6 pin 10 | board 2 h17 | board 2 d17 |
| 20 | 4 | U6 pin 10 to U6 pin 13 | board 2 c17 | board 2 d14 |
| 20 | 5 | U8 pin 4 (change 5) to U6 pin 4 | board 2 g34 | board 2 g16 |
| 20 | 6 | U8 pin 1 (change 10) to U6 pin 9 | board 2 g31 | board 2 d18 |
| 20 | 7 | U8 pin 13 (change 20) to U6 pin 12 | board 2 d34 | board 2 d15 |
| 20 | 8 | U9 pin 9 (CHANGE) to U7 pin 1 | board 2 d48 | board 2 g22 |
| 21 | 1 | U6 pin 3 to the VEND LED | board 2 g15 | board 2 d50 |
| 21 | 2 | VEND LED: long leg e50, short leg f50 | board 2 e50 | board 2 f50 |
| 21 | 3 | VEND LED 1 kΩ to ground | board 2 j50 | board 2 bottom − rail |
| 21 | 4 | U7 pin 3 to the CHANGE LED | board 2 g24 | board 2 d53 |
| 21 | 5 | CHANGE LED: long leg e53, short leg f53 | board 2 e53 | board 2 f53 |
| 21 | 6 | CHANGE LED 1 kΩ to ground | board 2 j53 | board 2 bottom − rail |
| 21 | 7 | U6 pin 6 to the 5 LED | board 2 g18 | board 2 d56 |
| 21 | 8 | 5 LED: long leg e56, short leg f56 | board 2 e56 | board 2 f56 |
| 21 | 9 | 5 LED 1 kΩ to ground | board 2 j56 | board 2 bottom − rail |
| 21 | 10 | U6 pin 8 to the 10 LED | board 2 d19 | board 2 d59 |
| 21 | 11 | 10 LED: long leg e59, short leg f59 | board 2 e59 | board 2 f59 |
| 21 | 12 | 10 LED 1 kΩ to ground | board 2 j59 | board 2 bottom − rail |
| 21 | 13 | U6 pin 11 to the 20 LED | board 2 d16 | board 2 d62 |
| 21 | 14 | 20 LED: long leg e62, short leg f62 | board 2 e62 | board 2 f62 |
| 21 | 15 | 20 LED 1 kΩ to ground | board 2 j62 | board 2 bottom − rail |

## Chip pinouts used

- CD4013: 1 Q1, 2 Q̄1, 3 CLK1, 4 R1, 5 D1, 6 S1, 7 VSS, 8 S2, 9 D2, 10 R2, 11 CLK2, 12 Q̄2, 13 Q2, 14 VDD
- CD4027: 1 Q2, 2 Q̄2, 3 CLK2, 4 R2, 5 K2, 6 J2, 7 S2, 8 VSS, 9 S1, 10 J1, 11 K1, 12 R1, 13 CLK1, 14 Q̄1, 15 Q1, 16 VDD
- 74HC08 / 74LS32: 1 1A, 2 1B, 3 1Y, 4 2A, 5 2B, 6 2Y, 7 GND, 8 3Y, 9 3A, 10 3B, 11 4Y, 12 4A, 13 4B, 14 VCC
- 74LS283: 1 Σ2, 2 B2, 3 A2, 4 Σ1, 5 A1, 6 B1, 7 C0, 8 GND, 9 C4, 10 Σ4, 11 B4, 12 A4, 13 Σ3, 14 A3, 15 B3, 16 VCC

Generated by `scripts/breadboard_full.py`, which also verifies the wiring.

# Breadboard build: vending controller with two 74LS283 chips (two breadboards)

A simple, working vending controller built only from parts in the team's kit. It has **two LEDs: VEND** (money ≥ price) **and CHANGE** (money > price). Every picture is drawn from one wiring list, and that list is checked by simulating the finished boards for all 64 button combinations, including the electrical limits of LS-TTL chips.

## Why the earlier wiring did not work

The earlier guides were drawn for **74HC** chips. Your adders are **SN74LS283N** (LS-TTL), and LS chips behave differently:

- An LS input pushes out up to 0.8 mA when it is at 0. Through a 10 kΩ pull-down that would need 8 V, so the input simply reads **1**: the buttons looked permanently pressed.
- A CD4069UBE output cannot reliably pull an LS input down to 0.
- An LS output can sink 8 mA but source only 0.4 mA, so an LED from the output to ground stays dim or dark.

This design avoids all three: no CMOS chips are mixed in, the pull-downs are 330 Ω, and the LEDs are driven from 5 V into the chip output.

## Parts

| Part | Qty | Used for |
|---|---|---|
| SN74LS283N 4-bit adder | 2 | U1 = VEND chip, U2 = CHANGE chip |
| Push button | 6 | 3 price buttons, 3 coin buttons |
| 330 Ω resistor | 5 | 3 price pull-downs, 2 LED resistors |
| 10 kΩ resistor | 3 | 3 coin pull-ups |
| Green LED | 2 | VEND, CHANGE |
| 103 capacitor (0.01 µF) | 2 | one across each chip's supply |
| Breadboard | 2 | board 1 = chips and LEDs, board 2 = buttons |
| Regulated 5 V supply, jumper wires | | |

Not needed: the third SN74LS283N, SN74HC08N, CD4027BE, CD4069UBE, CD4511BCN, HCF4013BE and SN74LS32N.

## How it works

- **Price** buttons SW4, SW5, SW6 are worth 5, 10 and 20. Pressed = 1. Items: Water 15 (SW4 + SW5), Juice 25 (SW4 + SW6), Biscuit 30 (SW5 + SW6).
- **Coin** buttons SW1, SW2, SW3 are worth 5, 10 and 20. They are wired to give **0 when pressed**, so the chips receive NOT money without an inverter.
- Each chip adds price + (NOT money) + carry-in. Its carry output (pin 9) is 1 when price − money + carry-in ≥ 1.
- **U1** has carry-in 0: pin 9 = 1 when price > money. The VEND LED lights when pin 9 is 0, i.e. **money ≥ price**.
- **U2** has carry-in 1: pin 9 = 1 when price ≥ money. The CHANGE LED lights when pin 9 is 0, i.e. **money > price**.

## How to read the pictures

- The board with the **blue frame and WORK HERE** tag is the one you work on in that step.
- Holes are named like `board 1 d21`: breadboard 1, row d, column 21. Columns 1 to 63, rows a to j.
- The five holes a to e of one column are connected; so are f to j. The centre gap separates them.
- Bright, numbered parts are new in this step; faded parts were added earlier. A wire's number is printed at both ends.
- Chip notches face LEFT: pin 1 bottom-left, pins 1 to 8 left to right along the bottom, 9 to 16 right to left along the top.

## Before you start

- If a board's power rails have a gap in the middle of the red/blue lines, bridge each rail across the gap.
- Tactile buttons have two legs that are always connected. They must be the two legs **across the centre gap**. If an LED acts as if a button is always pressed, turn that button a quarter turn.
- Buttons only act while held. Hold the item's price buttons with one hand and the coin buttons with the other.

## Step 1. Both breadboards · Prepare the breadboards and power rails

Put breadboard 2 directly below breadboard 1. Join the top and bottom rails of each board, join the two boards' rails, then connect the 5 V supply to the bottom rails of breadboard 2. Use a regulated 5 V supply (LS chips need 4.75 to 5.25 V). Keep it switched off until step 9.

![Step 1](step-01.png)

## Step 2. Breadboard 1 · Place the two 74LS283 chips and the capacitors

U1 and U2 are both SN74LS283N adders. Push each across the centre gap with the notch on the LEFT (pin 1 bottom-left). Put one 103 capacitor between the top + and − rails next to each chip.

![Step 2](step-02.png)

## Step 3. Breadboard 1 · Power both chips

Pin 16 is +5 V and pin 8 is ground on the 74LS283.

![Step 3](step-03.png)

## Step 4. Breadboard 1 · Tie the fixed inputs

Bit 4 is fixed: A4 to ground and B4 to 5 V on both chips. The carry-in is what makes the two chips different: U1 carry-in to ground (VEND chip), U2 carry-in to 5 V (CHANGE chip).

![Step 4](step-04.png)

## Step 5. Breadboard 2 · Add the three price buttons

Price buttons give 1 when pressed: the left leg gets 5 V, the right leg is the output with a 330 Ω resistor to ground. It must be 330 Ω, not 10 kΩ: a 10 kΩ resistor is too weak to hold an LS input at 0.

![Step 5](step-05.png)

## Step 6. Breadboard 2 · Add the three coin buttons

Coin buttons are wired the other way round: the left leg goes to GROUND and the right leg has a 10 kΩ resistor to 5 V. So a coin button gives 0 when pressed. That is on purpose: the adder needs NOT money, so no inverter chip is needed.

![Step 6](step-06.png)

## Step 7. Breadboard 2 → 1 · Wire the price buttons to the A inputs of both chips

Each price signal goes to the same pin on BOTH chips: a blue wire from the button up to U1, then a green wire from U1 across to the same pin of U2.

![Step 7](step-07.png)

## Step 8. Breadboard 2 → 1 · Wire the coin buttons to the B inputs of both chips

Same idea for the coins: a yellow wire from each coin button up to U1, then an orange wire from U1 across to the same pin of U2.

![Step 8](step-08.png)

## Step 9. Breadboard 1 · Add the VEND LED and test it

The LED goes from 5 V (through 330 Ω) to U1 pin 9, so it lights when pin 9 is LOW. It sits across the centre gap: long leg (+) in f46 on the resistor side, short leg in e46 on the chip side. Switch the power on and test.

![Step 9](step-09.png)

**Test now.** Hold SW4 + SW5 (Water, 15): VEND off. Also hold SW1 + SW2 (coins 5 + 10 = 15): VEND on. If it never lights, turn the LED round (long leg toward the resistor).

## Step 10. Breadboard 1 · Add the CHANGE LED and do the final test

Same as the VEND LED, but driven by U2 pin 9. It lights when money is more than the price.

![Step 10](step-10.png)

## Final test

| Item | Price buttons | Coin buttons | Money | VEND | CHANGE |
|---|---|---|---|---|---|
| Water (15) | SW4 + SW5 | none | 0 | off | off |
| Water (15) | SW4 + SW5 | SW2 | 10 | off | off |
| Water (15) | SW4 + SW5 | SW1 + SW2 | 15 | on | off |
| Water (15) | SW4 + SW5 | SW3 | 20 | on | on |
| Juice (25) | SW4 + SW6 | SW3 | 20 | off | off |
| Juice (25) | SW4 + SW6 | SW1 + SW3 | 25 | on | off |
| Juice (25) | SW4 + SW6 | SW2 + SW3 | 30 | on | on |
| Biscuit (30) | SW5 + SW6 | SW1 + SW3 | 25 | off | off |
| Biscuit (30) | SW5 + SW6 | SW2 + SW3 | 30 | on | off |
| Biscuit (30) | SW5 + SW6 | SW1 + SW2 + SW3 | 35 | on | on |

With no price button held the price is 0, so VEND is on even without coins. Always hold the item's buttons first.

## If something does not work

- **Nothing lights:** check the 5 V supply, the rail joins of step 1, and pins 16 and 8 of both chips.
- **An LED is always on or always off:** check that LED's direction, then the carry-in wire of its chip (U1 pin 7 to ground, U2 pin 7 to 5 V).
- **A button does nothing:** turn the button a quarter turn, then check its resistor value (330 Ω for price, 10 kΩ for coins).
- **Measure with a multimeter:** a price line reads below 0.8 V released and about 5 V pressed; a coin line reads about 4 V or more released and 0 V pressed.

## Complete wiring list

| Step | # | Connection | From | To |
|---|---|---|---|---|
| 1 | 1 | Join the two + rails of board 1 | board 1 top + rail | board 1 bottom + rail |
| 1 | 2 | Join the two − rails of board 1 | board 1 top − rail | board 1 bottom − rail |
| 1 | 3 | Join the two + rails of board 2 | board 2 top + rail | board 2 bottom + rail |
| 1 | 4 | Join the two − rails of board 2 | board 2 top − rail | board 2 bottom − rail |
| 1 | 5 | Board 1 bottom + rail to board 2 top + rail | board 1 bottom + rail | board 2 top + rail |
| 1 | 6 | Board 1 bottom − rail to board 2 top − rail | board 1 bottom − rail | board 2 top − rail |
| 2 | 1 | C1 103 (0.01 µF) next to U1 | board 1 top + rail | board 1 top − rail |
| 2 | 2 | C2 103 (0.01 µF) next to U2 | board 1 top + rail | board 1 top − rail |
| 3 | 1 | U1 pin 16 (VCC) to 5 V | board 1 top + rail | board 1 a18 |
| 3 | 2 | U2 pin 16 (VCC) to 5 V | board 1 top + rail | board 1 a34 |
| 3 | 3 | U1 pin 8 (GND) to ground | board 1 j25 | board 1 bottom − rail |
| 3 | 4 | U2 pin 8 (GND) to ground | board 1 j41 | board 1 bottom − rail |
| 4 | 1 | U1 pin 12 (A4) to ground | board 1 a22 | board 1 top − rail |
| 4 | 2 | U1 pin 11 (B4) to 5 V | board 1 top + rail | board 1 b23 |
| 4 | 3 | U1 pin 7 (carry in) to ground | board 1 j24 | board 1 bottom − rail |
| 4 | 4 | U2 pin 12 (A4) to ground | board 1 a38 | board 1 top − rail |
| 4 | 5 | U2 pin 11 (B4) to 5 V | board 1 top + rail | board 1 b39 |
| 4 | 6 | U2 pin 7 (carry in) to 5 V | board 1 j40 | board 1 bottom + rail |
| 5 | 1 | SW4 push button (price 5) | board 2 e3, e5 | board 2 f3, f5 |
| 5 | 2 | SW4: 5 V to the left leg | board 2 top + rail | board 2 a3 |
| 5 | 3 | SW4: 330 Ω pull-down, right leg to ground | board 2 b5 | board 2 top − rail |
| 5 | 4 | SW5 push button (price 10) | board 2 e9, e11 | board 2 f9, f11 |
| 5 | 5 | SW5: 5 V to the left leg | board 2 top + rail | board 2 a9 |
| 5 | 6 | SW5: 330 Ω pull-down, right leg to ground | board 2 b11 | board 2 top − rail |
| 5 | 7 | SW6 push button (price 20) | board 2 e15, e17 | board 2 f15, f17 |
| 5 | 8 | SW6: 5 V to the left leg | board 2 top + rail | board 2 a15 |
| 5 | 9 | SW6: 330 Ω pull-down, right leg to ground | board 2 b17 | board 2 top − rail |
| 6 | 1 | SW1 push button (coin 5) | board 2 e24, e26 | board 2 f24, f26 |
| 6 | 2 | SW1: ground to the left leg | board 2 top − rail | board 2 a24 |
| 6 | 3 | SW1: 10 kΩ pull-up, right leg to 5 V | board 2 b26 | board 2 top + rail |
| 6 | 4 | SW2 push button (coin 10) | board 2 e30, e32 | board 2 f30, f32 |
| 6 | 5 | SW2: ground to the left leg | board 2 top − rail | board 2 a30 |
| 6 | 6 | SW2: 10 kΩ pull-up, right leg to 5 V | board 2 b32 | board 2 top + rail |
| 6 | 7 | SW3 push button (coin 20) | board 2 e36, e38 | board 2 f36, f38 |
| 6 | 8 | SW3: ground to the left leg | board 2 top − rail | board 2 a36 |
| 6 | 9 | SW3: 10 kΩ pull-up, right leg to 5 V | board 2 b38 | board 2 top + rail |
| 7 | 1 | SW4 (price 5) to U1 pin 5 (A1) | board 2 c5 | board 1 g22 |
| 7 | 2 | SW5 (price 10) to U1 pin 3 (A2) | board 2 c11 | board 1 g20 |
| 7 | 3 | SW6 (price 20) to U1 pin 14 (A3) | board 2 c17 | board 1 d20 |
| 7 | 4 | U1 pin 5 to U2 pin 5 (A1) | board 1 i22 | board 1 i38 |
| 7 | 5 | U1 pin 3 to U2 pin 3 (A2) | board 1 h20 | board 1 h36 |
| 7 | 6 | U1 pin 14 to U2 pin 14 (A3) | board 1 c20 | board 1 c36 |
| 8 | 1 | SW1 (coin 5) to U1 pin 6 (B1) | board 2 c26 | board 1 g23 |
| 8 | 2 | SW2 (coin 10) to U1 pin 2 (B2) | board 2 c32 | board 1 h19 |
| 8 | 3 | SW3 (coin 20) to U1 pin 15 (B3) | board 2 c38 | board 1 d19 |
| 8 | 4 | U1 pin 6 to U2 pin 6 (B1) | board 1 j23 | board 1 j39 |
| 8 | 5 | U1 pin 2 to U2 pin 2 (B2) | board 1 g19 | board 1 g35 |
| 8 | 6 | U1 pin 15 to U2 pin 15 (B3) | board 1 b19 | board 1 b35 |
| 9 | 1 | R VEND 330 Ω, bottom + rail to j46 | board 1 bottom + rail | board 1 j46 |
| 9 | 2 | VEND LED: long leg f46, short leg e46 | board 1 f46 | board 1 e46 |
| 9 | 3 | U1 pin 9 (carry out) to the VEND LED | board 1 d25 | board 1 d46 |
| 10 | 1 | R CHANGE 330 Ω, bottom + rail to j50 | board 1 bottom + rail | board 1 j50 |
| 10 | 2 | CHANGE LED: long leg f50, short leg e50 | board 1 f50 | board 1 e50 |
| 10 | 3 | U2 pin 9 (carry out) to the CHANGE LED | board 1 d41 | board 1 d50 |

Generated by `scripts/breadboard_ls283.py`, which also verifies the wiring.
Datasheet values used: SN74LS283 input low current 0.8 mA (A, B) and 0.4 mA (C0), V_IL 0.8 V, I_OL 8 mA.

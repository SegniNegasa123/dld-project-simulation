# Breadboard build guide: 3-chip vending controller

Step-by-step wiring for the breadboard version of the vending machine controller: a 74HC04 (or CD4069UBE) inverter, a 74HC283 adder and a 74HC32 OR gate, six switches and two LEDs. Every picture is drawn from one wiring list, and that list is checked by simulating the finished board for all 64 switch combinations.

> **This guide needs 74HC chips (74HC283, 74HC04, 74HC32).** It does not work with an SN74LS283N. For the LS kit, use [`../breadboard-ls283/`](../breadboard-ls283/README.md).

A two-board version (chips on one board, switches on another) is in [`../breadboard-2boards/`](../breadboard-2boards/README.md).

## What the circuit does

- **Money** (SW1, SW2, SW3) is a 3-bit number: 1, 2 and 4 units (5, 10 and 20).
- **Price** (SW4, SW5, SW6) is a 3-bit number in the same units: Water 3 (SW4 + SW5), Juice 5 (SW4 + SW6), Biscuit 6 (SW5 + SW6).
- The adder computes money − price. **Green Vend LED** = money ≥ price.
- **Orange Change LED** = money > price (change is due).

## How to read the pictures

- Columns are numbered 1 to 63, rows are lettered a to j. A hole is named like `d21`: row d, column 21.
- The five holes a to e of one column are connected; so are f to j. The centre gap separates them.
- **Bright, numbered parts are new in this step.** Faded parts were added in earlier steps. A wire's number is printed at both of its ends.
- Wire colours: red = 5 V, black = ground, yellow = money, blue = price, green = inverted price, orange = carry, purple = zero detector, brown = change logic. Use any colour you have, but red and black for power help a lot.
- Chip notches always face LEFT. Pin 1 is then bottom-left; pins count left to right along the bottom and right to left along the top.

## Before you start

- Check whether your 830-point board's power rails are split in the middle (a gap in the red/blue lines). If they are, bridge each rail across the gap with a short wire.
- Push buttons only give a 1 while held. A 6-position DIP switch is easier for testing (it stays set) and wires the same way, one switch per button position.
- Tactile buttons can be put in rotated by 90°. If a switch output reads 1 without pressing, turn the button a quarter turn.
- A CD4069UBE has the same pinout as the 74HC04 and works here at 5 V, but it drives the orange LED weakly; use 1 kΩ for that LED, or a 74HC04 if you have one.

## Step 1. Prepare the breadboard and power rails

Join the top and bottom rails so 5 V and ground reach every part of the board, then connect the 5 V supply to the bottom rails. Keep the supply switched off until step 8.

![Step 1](step-01.png)

## Step 2. Place the three chips and the decoupling capacitors

Push each chip across the centre gap with its notch (the half-circle) on the LEFT, so pin 1 is bottom-left. Put one 0.1 µF capacitor (104) between the top + and − rails next to each chip.

![Step 2](step-02.png)

## Step 3. Power every chip

Each chip needs 5 V and ground. Red wires go to the + rail, black wires to the − rail.

![Step 3](step-03.png)

## Step 4. Tie the fixed inputs high or low

These adder and OR inputs never change. Carry-in and B3 go to 5 V, which turns the adder into a subtractor (money − price). A3 and the two inputs of the unused fourth OR gate go to ground.

![Step 4](step-04.png)

## Step 5. Add the six switches with pull-down resistors

Each push button sits across the centre gap. One side gets 5 V; the other side is the switch output and gets a 10 kΩ resistor to ground, so it reads 0 when released and 1 when pressed.

![Step 5](step-05.png)

## Step 6. Wire the money switches to the adder A inputs

SW1, SW2 and SW3 are the coin bits worth 1, 2 and 4 units (5, 10 and 20).

![Step 6](step-06.png)

## Step 7. Wire the price switches through the inverter to the adder B inputs

SW4, SW5 and SW6 set the price bits 1, 2 and 4. The inverter flips each bit before the adder, so the adder computes money + (NOT price) + 1 = money − price.

![Step 7](step-07.png)

## Step 8. Add the green Vend LED and test it

The adder's carry-out (pin 9) is 1 when money ≥ price. Long LED leg (+) goes to the resistor side. Now switch the power on and test: hold price and money buttons and check the green LED.

![Step 8](step-08.png)

**Test now.** Hold SW4 + SW5 (price 3, Water). Green LED off with no money; hold SW1 + SW2 too (money 3) and it turns on. If it never lights, check the LED direction (long leg toward the resistor).

## Step 9. Build the zero detector from the OR gates

OR gate 1 and OR gate 2 combine the three difference bits. Their output (U3 pin 6) is 1 whenever money − price is not zero.

![Step 9](step-09.png)

## Step 10. Feed the three spare inverters

The change logic uses the last three inverters of U1. This step wires their inputs: the zero detector (U3 pin 6), the adder carry-out (U2 pin 9) and OR gate 3 (U3 pin 8).

![Step 10](step-10.png)

## Step 11. Connect the inverter outputs and add the orange Change LED

Inverters 4 and 5 feed OR gate 3, and inverter 6 drives the Change LED. Together: Change = NOT( NOT(not zero) OR NOT(carry) ) = (difference not zero) AND (money ≥ price), so the orange LED lights only when money is more than the price.

![Step 11](step-11.png)

## Final test

Hold the buttons for each row and compare both LEDs.

| Item | Price buttons | Money buttons | Money | Vend (green) | Change (orange) |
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

With no price buttons held, the price is 0, so the green LED is on even without money. That is expected for this circuit: always select an item first.

## Complete wiring list

| Step | # | Connection | From | To |
|---|---|---|---|---|
| 1 | 1 | Join the two + rails | top + rail | bottom + rail |
| 1 | 2 | Join the two − rails | top − rail | bottom − rail |
| 2 | 1 | C1 0.1 µF next to U1 | top + rail | top − rail |
| 2 | 2 | C2 0.1 µF next to U2 | top + rail | top − rail |
| 2 | 3 | C3 0.1 µF next to U3 | top + rail | top − rail |
| 3 | 1 | U1 pin 14 (VCC) to 5 V | top + rail | a4 |
| 3 | 2 | U2 pin 16 (VCC) to 5 V | top + rail | a14 |
| 3 | 3 | U3 pin 14 (VCC) to 5 V | top + rail | a25 |
| 3 | 4 | U1 pin 7 (GND) to ground | j10 | bottom − rail |
| 3 | 5 | U2 pin 8 (GND) to ground | j21 | bottom − rail |
| 3 | 6 | U3 pin 7 (GND) to ground | j31 | bottom − rail |
| 4 | 1 | U2 pin 7 (carry in) to 5 V | j20 | bottom + rail |
| 4 | 2 | U2 pin 11 (B3) to 5 V | top + rail | a19 |
| 4 | 3 | U2 pin 12 (A3) to ground | a18 | top − rail |
| 4 | 4 | U3 pin 13 (unused gate) to ground | a26 | top − rail |
| 4 | 5 | U3 pin 12 (unused gate) to ground | a27 | top − rail |
| 5 | 1 | SW4 push button | e41, e43 | f41, f43 |
| 5 | 2 | SW4: 5 V to the left leg | top + rail | a41 |
| 5 | 3 | SW4: 10 kΩ pull-down from the right leg to ground | b43 | top − rail |
| 5 | 4 | SW5 push button | e45, e47 | f45, f47 |
| 5 | 5 | SW5: 5 V to the left leg | top + rail | a45 |
| 5 | 6 | SW5: 10 kΩ pull-down from the right leg to ground | b47 | top − rail |
| 5 | 7 | SW6 push button | e49, e51 | f49, f51 |
| 5 | 8 | SW6: 5 V to the left leg | top + rail | a49 |
| 5 | 9 | SW6: 10 kΩ pull-down from the right leg to ground | b51 | top − rail |
| 5 | 10 | SW1 push button | e53, e55 | f53, f55 |
| 5 | 11 | SW1: 5 V to the left leg | top + rail | a53 |
| 5 | 12 | SW1: 10 kΩ pull-down from the right leg to ground | b55 | top − rail |
| 5 | 13 | SW2 push button | e57, e59 | f57, f59 |
| 5 | 14 | SW2: 5 V to the left leg | top + rail | a57 |
| 5 | 15 | SW2: 10 kΩ pull-down from the right leg to ground | b59 | top − rail |
| 5 | 16 | SW3 push button | e61, e63 | f61, f63 |
| 5 | 17 | SW3: 5 V to the left leg | top + rail | a61 |
| 5 | 18 | SW3: 10 kΩ pull-down from the right leg to ground | b63 | top − rail |
| 6 | 1 | SW1 (1) to U2 pin 5 (A0) | c55 | g18 |
| 6 | 2 | SW2 (2) to U2 pin 3 (A1) | c59 | g16 |
| 6 | 3 | SW3 (4) to U2 pin 14 (A2) | c63 | d16 |
| 7 | 1 | SW4 (1) to U1 pin 1 (input 1A) | c43 | g4 |
| 7 | 2 | SW5 (2) to U1 pin 3 (input 2A) | c47 | g6 |
| 7 | 3 | SW6 (4) to U1 pin 5 (input 3A) | c51 | g8 |
| 7 | 4 | U1 pin 2 (1Y) to U2 pin 6 (B0) | h5 | h19 |
| 7 | 5 | U1 pin 4 (2Y) to U2 pin 2 (B1) | i7 | i15 |
| 7 | 6 | U1 pin 6 (3Y) to U2 pin 15 (B2) | h9 | b15 |
| 8 | 1 | U2 pin 9 (carry out) to the Vend LED resistor | c21 | d32 |
| 8 | 2 | R7 1 kΩ (330 Ω to 1 kΩ) | b32 | b35 |
| 8 | 3 | Vend LED, green: long leg in a35, short leg in − rail | a35 | top − rail |
| 9 | 1 | U2 pin 4 (S0) to U3 pin 1 (1A) | h17 | g25 |
| 9 | 2 | U2 pin 1 (S1) to U3 pin 2 (1B) | h14 | g26 |
| 9 | 3 | U3 pin 3 (1Y) to U3 pin 4 (2A) | h27 | h28 |
| 9 | 4 | U2 pin 13 (S2) to U3 pin 5 (2B) | b17 | g29 |
| 10 | 1 | U3 pin 6 (2Y) to U1 pin 9 (4A) | i30 | b9 |
| 10 | 2 | U2 pin 9 (carry out) to U1 pin 11 (5A) | d21 | c7 |
| 10 | 3 | U3 pin 8 (3Y) to U1 pin 13 (6A) | b31 | c5 |
| 11 | 1 | U1 pin 8 (4Y) to U3 pin 9 (3A) | b10 | b30 |
| 11 | 2 | U1 pin 10 (5Y) to U3 pin 10 (3B) | b8 | c29 |
| 11 | 3 | U1 pin 12 (6Y) to the Change LED resistor | b6 | d36 |
| 11 | 4 | R8 1 kΩ (330 Ω to 1 kΩ) | b36 | b39 |
| 11 | 5 | Change LED, orange: long leg in a39, short leg in − rail | a39 | top − rail |

Generated by `scripts/breadboard_guide.py`, which also verifies the wiring.

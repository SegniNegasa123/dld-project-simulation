"""
Automated Vending Machine Controller with Change Calculation
=============================================================
SINGLE SOURCE OF TRUTH for the chip-level design.

Every generator (Verilog structural model, web-simulator netlist, Logisim
circuit, breadboard/Proteus wiring table) reads THIS file, so all simulation
views are guaranteed to describe exactly the same circuit.

Number system
-------------
All coin values and prices are multiples of 5, so the datapath counts in
"credit units" of 5:   1 LSB = 5 currency units.

    coin 5  -> 1 (0001)    coin 10 -> 2 (0010)    coin 20 -> 4 (0100)
    Water 15 -> 3 (0011)   Juice 25 -> 5 (0101)   Biscuit 30 -> 6 (0110)

A 4-bit register therefore holds 0..15 units = 0..75. One 74HC173, one
74HC85 and one 74HC283 per arithmetic function are enough.
"""

# --------------------------------------------------------------------------
# Design parameters (report's illustrative values)
# --------------------------------------------------------------------------
UNIT = 5
COINS = {"K5": 5, "K10": 10, "K20": 20}
PRODUCTS = [  # (select code, name, price, initial stock)
    (1, "Water", 15, 5),
    (2, "Juice", 25, 3),
    (3, "Biscuit", 30, 2),
]
CREDIT_BITS = 4

# --------------------------------------------------------------------------
# Chip library: functional pin name -> physical DIP pin number (datasheet)
# --------------------------------------------------------------------------
CHIP_TYPES = {
    "hc175": dict(part="74HC175", desc="Quad D flip-flop, common clock, async clear, Q and /Q", pins=16, pinmap={
        "nMR": 1, "Q0": 2, "nQ0": 3, "D0": 4, "D1": 5, "nQ1": 6, "Q1": 7, "GND": 8,
        "CP": 9, "Q2": 10, "nQ2": 11, "D2": 12, "D3": 13, "nQ3": 14, "Q3": 15, "VCC": 16}),
    "hc74": dict(part="74HC74", desc="Dual D flip-flop with async set/reset", pins=14, pinmap={
        "nRD_1": 1, "D_1": 2, "CP_1": 3, "nSD_1": 4, "Q_1": 5, "nQ_1": 6, "GND": 7,
        "nQ_2": 8, "Q_2": 9, "nSD_2": 10, "CP_2": 11, "D_2": 12, "nRD_2": 13, "VCC": 14}),
    "hc139": dict(part="74HC139", desc="Dual 2-to-4 line decoder, active-low outputs", pins=16, pinmap={
        "nE_1": 1, "A0_1": 2, "A1_1": 3, "nY0_1": 4, "nY1_1": 5, "nY2_1": 6, "nY3_1": 7, "GND": 8,
        "nY3_2": 9, "nY2_2": 10, "nY1_2": 11, "nY0_2": 12, "A1_2": 13, "A0_2": 14, "nE_2": 15, "VCC": 16}),
    "hc283": dict(part="74HC283", desc="4-bit binary full adder with fast carry", pins=16, pinmap={
        "S1": 1, "B1": 2, "A1": 3, "S0": 4, "A0": 5, "B0": 6, "CIN": 7, "GND": 8,
        "COUT": 9, "S3": 10, "B3": 11, "A3": 12, "S2": 13, "A2": 14, "B2": 15, "VCC": 16}),
    "hc85": dict(part="74HC85", desc="4-bit magnitude comparator", pins=16, pinmap={
        "B3": 1, "IALTB": 2, "IAEQB": 3, "IAGTB": 4, "QAGTB": 5, "QAEQB": 6, "QALTB": 7, "GND": 8,
        "B0": 9, "A0": 10, "B1": 11, "A1": 12, "A2": 13, "B2": 14, "A3": 15, "VCC": 16}),
    "hc157": dict(part="74HC157", desc="Quad 2-input multiplexer with enable (outputs LOW when /E=1)", pins=16, pinmap={
        "S": 1, "I0_1": 2, "I1_1": 3, "Y_1": 4, "I0_2": 5, "I1_2": 6, "Y_2": 7, "GND": 8,
        "Y_3": 9, "I1_3": 10, "I0_3": 11, "Y_4": 12, "I1_4": 13, "I0_4": 14, "nE": 15, "VCC": 16}),
    "hc173": dict(part="74HC173", desc="4-bit D register, load enable, async clear, 3-state", pins=16, pinmap={
        "OE1": 1, "OE2": 2, "Q0": 3, "Q1": 4, "Q2": 5, "Q3": 6, "CP": 7, "GND": 8,
        "nE1": 9, "nE2": 10, "D3": 11, "D2": 12, "D1": 13, "D0": 14, "MR": 15, "VCC": 16}),
    "hc161": dict(part="74HC161", desc="4-bit sync binary counter, sync load, async clear", pins=16, pinmap={
        "nMR": 1, "CP": 2, "D0": 3, "D1": 4, "D2": 5, "D3": 6, "CEP": 7, "GND": 8,
        "nPE": 9, "CET": 10, "Q3": 11, "Q2": 12, "Q1": 13, "Q0": 14, "TC": 15, "VCC": 16}),
    "hc4511": dict(part="74HC4511", desc="BCD to 7-segment latch/decoder/driver", pins=16, pinmap={
        "B": 1, "C": 2, "nLT": 3, "nBL": 4, "LE": 5, "D": 6, "A": 7, "GND": 8,
        "e": 9, "d": 10, "c": 11, "b": 12, "a": 13, "g": 14, "f": 15, "VCC": 16}),
    "hc00": dict(part="74HC00", desc="Quad 2-input NAND", pins=14, pinmap={
        "A_1": 1, "B_1": 2, "Y_1": 3, "A_2": 4, "B_2": 5, "Y_2": 6, "GND": 7,
        "Y_3": 8, "A_3": 9, "B_3": 10, "Y_4": 11, "A_4": 12, "B_4": 13, "VCC": 14}),
    "hc04": dict(part="74HC04", desc="Hex inverter", pins=14, pinmap={
        "A_1": 1, "Y_1": 2, "A_2": 3, "Y_2": 4, "A_3": 5, "Y_3": 6, "GND": 7,
        "Y_4": 8, "A_4": 9, "Y_5": 10, "A_5": 11, "Y_6": 12, "A_6": 13, "VCC": 14}),
    "hc11": dict(part="74HC11", desc="Triple 3-input AND", pins=14, pinmap={
        "A_1": 1, "B_1": 2, "A_2": 3, "B_2": 4, "C_2": 5, "Y_2": 6, "GND": 7,
        "Y_3": 8, "A_3": 9, "B_3": 10, "C_3": 11, "Y_1": 12, "C_1": 13, "VCC": 14}),
    "hc21": dict(part="74HC21", desc="Dual 4-input AND", pins=14, pinmap={
        "A_1": 1, "B_1": 2, "C_1": 4, "D_1": 5, "Y_1": 6, "GND": 7,
        "Y_2": 8, "A_2": 9, "B_2": 10, "C_2": 12, "D_2": 13, "VCC": 14}),
    "hc27": dict(part="74HC27", desc="Triple 3-input NOR", pins=14, pinmap={
        "A_1": 1, "B_1": 2, "A_2": 3, "B_2": 4, "C_2": 5, "Y_2": 6, "GND": 7,
        "Y_3": 8, "A_3": 9, "B_3": 10, "C_3": 11, "Y_1": 12, "C_1": 13, "VCC": 14}),
}

# Output pins of every chip type (everything else is an input)
OUTPUT_PINS = {
    "hc175": {"Q0", "nQ0", "Q1", "nQ1", "Q2", "nQ2", "Q3", "nQ3"},
    "hc74": {"Q_1", "nQ_1", "Q_2", "nQ_2"},
    "hc139": {f"nY{i}_{u}" for i in range(4) for u in (1, 2)},
    "hc283": {"S0", "S1", "S2", "S3", "COUT"},
    "hc85": {"QALTB", "QAEQB", "QAGTB"},
    "hc157": {"Y_1", "Y_2", "Y_3", "Y_4"},
    "hc173": {"Q0", "Q1", "Q2", "Q3"},
    "hc161": {"Q0", "Q1", "Q2", "Q3", "TC"},
    "hc4511": {"a", "b", "c", "d", "e", "f", "g"},
    "hc00": {"Y_1", "Y_2", "Y_3", "Y_4"},
    "hc04": {f"Y_{i}" for i in range(1, 7)},
    "hc11": {"Y_1", "Y_2", "Y_3"},
    "hc21": {"Y_1", "Y_2"},
    "hc27": {"Y_1", "Y_2", "Y_3"},
}


def _inv_stock_bits(stock):
    """74HC161 holds the ONE'S COMPLEMENT of the stock: counting UP the
    complement counts the stock DOWN, and TC (Q=1111) <=> stock = 0."""
    q = (~stock) & 0xF
    return ["VCC" if (q >> i) & 1 else "GND" for i in range(4)]


_W, _J, _B = (_inv_stock_bits(p[3]) for p in PRODUCTS)

# --------------------------------------------------------------------------
# Chip instances.   refdes -> (type, block, function, {pin: net})
# Unconnected outputs are simply omitted.
# --------------------------------------------------------------------------
CHIPS = {
    # ---------------- Input conditioning ---------------------------------
    "U1": ("hc175", "input", "Button synchronizer (stage 1) + reset synchronizer stage 1", {
        "nMR": "RESET_N", "CP": "CLK",
        "D0": "BTN_INS", "D1": "BTN_BUY", "D2": "BTN_CAN", "D3": "VCC",
        "Q0": "S_INS", "Q1": "S_BUY", "Q2": "S_CAN", "Q3": "RST_S1"}),
    "U2": ("hc175", "input", "Edge detector (stage 2) + reset synchronizer stage 2", {
        "nMR": "RESET_N", "CP": "CLK",
        "D0": "S_INS", "D1": "S_BUY", "D2": "S_CAN", "D3": "RST_S1",
        "nQ0": "NP_INS", "nQ1": "NP_BUY", "nQ2": "NP_CAN", "Q3": "RST_N_SYNC", "nQ3": "RST_SYNC"}),
    # ---------------- Control unit (FSM) ---------------------------------
    "U3": ("hc74", "control", "FSM state register: FF1 = VEND, FF2 = DONE", {
        "nRD_1": "RESET_N", "nSD_1": "VCC", "CP_1": "CLK", "D_1": "GO", "Q_1": "V", "nQ_1": "V_N",
        "nRD_2": "RESET_N", "nSD_2": "VCC", "CP_2": "CLK", "D_2": "D_NEXT", "Q_2": "D"}),
    "U4": ("hc139", "control", "1: FSM minterm generator (m2 = D·/CLR)   2: product-select decoder", {
        "nE_1": "GND", "A1_1": "D", "A0_1": "CLR", "nY2_1": "M2_N",
        "nE_2": "D", "A1_2": "SL1", "A0_2": "SL0",
        "nY0_2": "SEL_OK", "nY1_2": "YW_N", "nY2_2": "YJ_N", "nY3_2": "YB_N"}),
    # ---------------- Datapath -------------------------------------------
    "U5": ("hc283", "datapath", "Credit adder: SUM = CREDIT + COIN", {
        "A0": "C0", "A1": "C1", "A2": "C2", "A3": "C3",
        "B0": "K5", "B1": "K10", "B2": "K20", "B3": "GND", "CIN": "GND",
        "S0": "SUM0", "S1": "SUM1", "S2": "SUM2", "S3": "SUM3", "COUT": "OVF"}),
    "U6": ("hc283", "datapath", "Change subtractor: DIFF = CREDIT + (-PRICE)", {
        "A0": "C0", "A1": "C1", "A2": "C2", "A3": "C3",
        "B0": "P0", "B1": "P2", "B2": "W", "B3": "SEL_OK", "CIN": "GND",
        "S0": "DIFF0", "S1": "DIFF1", "S2": "DIFF2", "S3": "DIFF3", "COUT": "NBORROW"}),
    "U7": ("hc85", "datapath", "Payment comparator: CREDIT vs PRICE", {
        "A0": "C0", "A1": "C1", "A2": "C2", "A3": "C3",
        "B0": "P0", "B1": "P1", "B2": "P2", "B3": "GND",
        "IALTB": "GND", "IAEQB": "VCC", "IAGTB": "GND",
        "QALTB": "LT", "QAEQB": "EQ", "QAGTB": "GT"}),
    "U8": ("hc157", "datapath", "Register input mux: SUM / DIFF / 0 (sync clear via /E)", {
        "S": "V", "nE": "CLR",
        "I0_1": "SUM0", "I1_1": "DIFF0", "Y_1": "Y0",
        "I0_2": "SUM1", "I1_2": "DIFF1", "Y_2": "Y1",
        "I0_3": "SUM2", "I1_3": "DIFF2", "Y_3": "Y2",
        "I0_4": "SUM3", "I1_4": "DIFF3", "Y_4": "Y3"}),
    "U9": ("hc173", "datapath", "Credit / change register (accumulator)", {
        "CP": "CLK", "MR": "RST_SYNC", "nE1": "LD_N", "nE2": "GND", "OE1": "GND", "OE2": "GND",
        "D0": "Y0", "D1": "Y1", "D2": "Y2", "D3": "Y3",
        "Q0": "C0", "Q1": "C1", "Q2": "C2", "Q3": "C3"}),
    "U20": ("hc173", "input", "Selection register: freezes SEL on the BUY edge and while dispensing", {
        "CP": "CLK", "MR": "RST_SYNC", "nE1": "V", "nE2": "GO", "OE1": "GND", "OE2": "GND",
        "D0": "SEL0", "D1": "SEL1", "D2": "GND", "D3": "GND",
        "Q0": "SL0", "Q1": "SL1"}),
    # ---------------- Inventory ------------------------------------------
    "U10": ("hc161", "inventory", f"Water inventory (holds ~stock, init {PRODUCTS[0][3]})", {
        "CP": "CLK", "nMR": "VCC", "nPE": "RST_N_SYNC", "CEP": "V", "CET": "W",
        "D0": _W[0], "D1": _W[1], "D2": _W[2], "D3": _W[3],
        "Q0": "QW0", "Q1": "QW1", "Q2": "QW2", "Q3": "QW3", "TC": "TC_W"}),
    "U11": ("hc161", "inventory", f"Juice inventory (holds ~stock, init {PRODUCTS[1][3]})", {
        "CP": "CLK", "nMR": "VCC", "nPE": "RST_N_SYNC", "CEP": "V", "CET": "J",
        "D0": _J[0], "D1": _J[1], "D2": _J[2], "D3": _J[3],
        "Q0": "QJ0", "Q1": "QJ1", "Q2": "QJ2", "Q3": "QJ3", "TC": "TC_J"}),
    "U12": ("hc161", "inventory", f"Biscuit inventory (holds ~stock, init {PRODUCTS[2][3]})", {
        "CP": "CLK", "nMR": "VCC", "nPE": "RST_N_SYNC", "CEP": "V", "CET": "B",
        "D0": _B[0], "D1": _B[1], "D2": _B[2], "D3": _B[3],
        "Q0": "QB0", "Q1": "QB1", "Q2": "QB2", "Q3": "QB3", "TC": "TC_B"}),
    # ---------------- Glue logic (every gate used) ------------------------
    "U13": ("hc04", "glue", "Inverters", {
        "A_1": "YW_N", "Y_1": "W",
        "A_2": "YJ_N", "Y_2": "J",
        "A_3": "YB_N", "Y_3": "B",
        "A_4": "LT", "Y_4": "GE",
        "A_5": "OVF", "Y_5": "NOVF",
        "A_6": "NEMPTY", "Y_6": "EMPTY"}),
    "U14": ("hc00", "glue", "Price ROM (decoder+NAND) and FSM next-state DONE", {
        "A_1": "YW_N", "B_1": "YJ_N", "Y_1": "P0",
        "A_2": "YW_N", "B_2": "YB_N", "Y_2": "P1",
        "A_3": "YJ_N", "B_3": "YB_N", "Y_3": "P2",
        "A_4": "V_N", "B_4": "M2_N", "Y_4": "D_NEXT"}),
    "U15": ("hc11", "glue", "GO, CLR, CHANGE", {
        "A_1": "READY", "B_1": "S_BUY", "C_1": "NP_BUY", "Y_1": "GO",
        "A_2": "S_CAN", "B_2": "NP_CAN", "C_2": "V_N", "Y_2": "CLR",
        "A_3": "D", "B_3": "GT", "C_3": "VCC", "Y_3": "CHANGE"}),
    "U16": ("hc21", "glue", "READY, ACCEPT", {
        "A_1": "IDLE_OK", "B_1": "SEL_OK", "C_1": "NEMPTY", "D_1": "GE", "Y_1": "READY",
        "A_2": "S_INS", "B_2": "NP_INS", "C_2": "IDLE_OK", "D_2": "NOVF", "Y_2": "ACCEPT"}),
    "U17": ("hc27", "glue", "NEMPTY, /LD, IDLE_OK", {
        "A_1": "TC_W", "B_1": "TC_J", "C_1": "TC_B", "Y_1": "NEMPTY",
        "A_2": "ACCEPT", "B_2": "V", "C_2": "CLR", "Y_2": "LD_N",
        "A_3": "V", "B_3": "D", "C_3": "CLR", "Y_3": "IDLE_OK"}),
    # ---------------- Display --------------------------------------------
    "U18": ("hc4511", "display", "Tens digit = CREDIT[3:1]  (value*5 div 10)", {
        "A": "C1", "B": "C2", "C": "C3", "D": "GND", "nLT": "VCC", "nBL": "VCC", "LE": "GND",
        "a": "T_a", "b": "T_b", "c": "T_c", "d": "T_d", "e": "T_e", "f": "T_f", "g": "T_g"}),
    "U19": ("hc4511", "display", "Ones digit = 5 if CREDIT[0] else 0", {
        "A": "C0", "B": "GND", "C": "C0", "D": "GND", "nLT": "VCC", "nBL": "VCC", "LE": "GND",
        "a": "O_a", "b": "O_b", "c": "O_c", "d": "O_d", "e": "O_e", "f": "O_f", "g": "O_g"}),
}

# --------------------------------------------------------------------------
# Board-level I/O (what the user touches / sees)
# --------------------------------------------------------------------------
INPUTS = ["CLK", "RESET_N", "BTN_INS", "BTN_BUY", "BTN_CAN", "K5", "K10", "K20", "SEL1", "SEL0"]

LEDS = [  # (refdes, net, colour, label)
    ("D1", "READY", "green", "READY (can buy)"),
    ("D2", "LT", "red", "INSUFFICIENT CREDIT"),
    ("D3", "EMPTY", "amber", "OUT OF STOCK"),
    ("D4", "V", "blue", "DISPENSE"),
    ("D5", "CHANGE", "yellow", "CHANGE DUE"),
    ("D6", "D", "green", "TRANSACTION COMPLETE"),
]

INPUT_DEVICES = [  # (refdes, net, device, label)
    ("SW1-1", "K5", "DIP switch", "Coin 5"),
    ("SW1-2", "K10", "DIP switch", "Coin 10"),
    ("SW1-3", "K20", "DIP switch", "Coin 20"),
    ("SW1-4", "SEL1", "DIP switch", "Product select bit 1"),
    ("SW1-5", "SEL0", "DIP switch", "Product select bit 0"),
    ("SB1", "BTN_INS", "Push button (pull-down)", "INSERT coin"),
    ("SB2", "BTN_BUY", "Push button (pull-down)", "BUY (confirm selection)"),
    ("SB3", "BTN_CAN", "Push button (pull-down)", "CANCEL / COLLECT"),
    ("SB4", "RESET_N", "Push button (pull-up, active LOW)", "RESET / restock"),
]

# Everything on the board that is not one of the 20 logic ICs
# (qty, part, use, refs) - read by the BOM generators (docs and web page)
BOARD_PARTS = [
    (1, "NE555 timer", "System clock, astable: f = 1.44 / ((RA + 2 RB) C) = 1.44 / ((1 k + 2 x 2.2 k) x 10 uF) = 26.7 Hz. "
        "The 37.5 ms period is longer than switch bounce, so sampling the buttons also debounces them", "U21"),
    (2, "7-segment display, common cathode", "Credit / change: tens (U18) and ones (U19)", "DS1, DS2"),
    (6, "LED, 5 mm", "READY green, INSUFFICIENT red, OUT OF STOCK amber, DISPENSE blue, CHANGE yellow, COMPLETE green", "D1-D6"),
    (1, "DIP switch, 5 positions", "K5, K10, K20 coin value; SEL1, SEL0 product select", "SW1"),
    (4, "Push button, momentary", "INSERT, BUY, CANCEL / COLLECT, RESET", "SB1-SB4"),
    (14, "Resistor 330 Ohm", "Segment current limit, about 9 mA per segment", "R1-R14"),
    (7, "Resistor 1 kOhm", "6 LEDs (about 3 mA, inside the 74HC 4 mA output rating) and 555 RA", "R15-R21"),
    (1, "Resistor 2.2 kOhm", "555 RB", "R22"),
    (9, "Resistor 10 kOhm", "Pull-downs for SW1 (5) and SB1-SB3; pull-up for RESET", "R23-R31"),
    (1, "Capacitor 10 uF", "555 timing capacitor", "C1"),
    (1, "Capacitor 10 nF", "555 control-voltage pin", "C2"),
    (1, "Capacitor 22 uF", "Power-on reset: with the 10 kOhm pull-up holds RESET low for about 6 clocks", "C3"),
    (21, "Capacitor 100 nF", "Decoupling, one at each IC's VCC pin", "C4-C24"),
    (1, "Capacitor 100 uF", "Bulk decoupling at the supply input", "C25"),
    (1, "5 V supply", "Regulated (USB 5 V or 7805), 200 mA is ample", "-"),
    (4, "Breadboard, 830 points", "21 DIP ICs at about 6 per board, plus displays, LEDs and switches", "-"),
    (1, "Jumper wire kit", "About 300 connections (see docs/wiring_table.md)", "-"),
]

# Probe outputs exported by the structural model for verification
PROBES = ["C0", "C1", "C2", "C3", "V", "D", "READY", "LT", "EQ", "GT", "EMPTY", "CHANGE",
          "GO", "ACCEPT", "CLR", "LD_N", "OVF", "NBORROW", "SEL_OK",
          "DIFF0", "DIFF1", "DIFF2", "DIFF3", "SUM0", "SUM1", "SUM2", "SUM3",
          "QW0", "QW1", "QW2", "QW3", "QJ0", "QJ1", "QJ2", "QJ3", "QB0", "QB1", "QB2", "QB3",
          "T_a", "T_b", "T_c", "T_d", "T_e", "T_f", "T_g",
          "O_a", "O_b", "O_c", "O_d", "O_e", "O_f", "O_g",
          "S_INS", "S_BUY", "S_CAN", "NP_INS", "NP_BUY", "NP_CAN", "RST_SYNC", "RST_N_SYNC",
          "P0", "P1", "P2", "W", "J", "B", "IDLE_OK", "SL0", "SL1", "Y0", "Y1", "Y2", "Y3", "D_NEXT", "NEMPTY"]


# --------------------------------------------------------------------------
# Netlist utilities + design-rule checks
# --------------------------------------------------------------------------
def nets():
    """net -> list of (refdes, pin_name, direction)"""
    out = {}
    for ref, (typ, _blk, _fn, conns) in CHIPS.items():
        for pin, net in conns.items():
            d = "out" if pin in OUTPUT_PINS[typ] else "in"
            out.setdefault(net, []).append((ref, pin, d))
    return out


def drc():
    """Electrical rule check: every net has exactly one driver (or is a board
    input/power rail), every chip input is connected, pin names are valid."""
    errors = []
    for ref, (typ, _b, _f, conns) in CHIPS.items():
        pm = CHIP_TYPES[typ]["pinmap"]
        for pin in conns:
            if pin not in pm:
                errors.append(f"{ref}: unknown pin {pin} for {typ}")
        for pin in pm:
            if pin in ("VCC", "GND") or pin in OUTPUT_PINS[typ]:
                continue
            if pin not in conns:
                errors.append(f"{ref}.{pin} ({typ}) input left floating")
    for net, users in nets().items():
        drivers = [u for u in users if u[2] == "out"]
        if net in ("VCC", "GND") or net in INPUTS:
            if drivers:
                errors.append(f"net {net} is a rail/input but driven by {drivers}")
            continue
        if len(drivers) != 1:
            errors.append(f"net {net} has {len(drivers)} drivers: {drivers}")
        loads = [u for u in users if u[2] == "in"]
        board_uses = [l for l in LEDS if l[1] == net]
        if not loads and not board_uses and net not in PROBES:
            errors.append(f"net {net} has no load")
    return errors


if __name__ == "__main__":
    errs = drc()
    n_ics = len(CHIPS)
    print(f"{n_ics} ICs, {len(nets())} nets")
    for e in errs:
        print("DRC:", e)
    print("DRC PASS" if not errs else f"DRC FAIL ({len(errs)})")

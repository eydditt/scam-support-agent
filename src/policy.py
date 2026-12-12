from bisect import bisect_right
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re

BASELINE = json.loads((Path(__file__).resolve().parents[1] / "policy.json").read_text(encoding="utf-8-sig"))
RULES = BASELINE["rules"]
AMOUNT = r"\d+(?:,\d{3})*(?:\.\d{1,2})?"
CURRENCY = re.compile(r"\b(?:RM|MYR)\s*(" + AMOUNT + r")(?![\d.])", re.I)
SIGNALS = {
    "scam": r"\b(scam(?:med|mer)?|fraud|tipu|ditipu|penipu|safe account|akaun selamat|phishing)\b",
    "pending": r"\b(pending|belum selesai|belum lepas|masih proses|tertunda|stop.{0,24}transfer)\b",
    "sent": r"\b(already (?:sent|paid|transferred)|went through|completed|settled|dah (?:hantar|transfer|masuk)|sudah (?:hantar|pindah)|duit.{0,12}hilang)\b",
    "takeover": r"\b(unauthori[sz]ed|didn.t make|did not make|account takeover|hacked|new device|bukan saya|bukan aku|tak buat|kena hack|unknown device)\b",
    "payment": r"\b(failed|missing payment|didn.t go through|gagal|tak masuk|not received|top.?up)\b",
    "merchant": r"\b(merchant|seller|peniaga|kedai|barang|order)\b",
    "resolved": r"\b(?:false alarm|i (?:now )?recogni[sz]e (?:it|the (?:transfer|payment))|it was my own (?:transfer|payment)|saya (?:dah |sudah )?kenal transaksi|saya sendiri yang buat transaksi)\b",
    "history": r"\b(history|sejarah|senarai transaksi|statement)\b",
    "impersonation": r"\b(claim(?:ed|ing) to be|pretend(?:ed|ing)?|said (?:they|he|she) (?:was|were)|from (?:the )?bank|daripada bank|menyamar|mengaku|safe account|akaun selamat)\b",
    "pressure": r"\b(rush(?:ed)?|urgent|threat(?:en(?:ed)?)?|immediately|cepat|desak|ugut|sekarang juga)\b",
    "vulnerability": r"\b(elderly|senior citizen|minor|underage|self.harm|suicid\w*|coerc\w*|terrified|panic\w*|warga emas|bawah umur|bunuh diri|paksa\w*|panik)\b",
    "authority": r"\b(police|lawyer|regulator|media|polis|peguam|wartawan|bank negara)\b",
    "human": r"(?:\b(?:speak|talk|connect|transfer|pass|want|need|cakap|minta|nak|mahu|sambung)\b.{0,30}\b(?:human|staff|person|pegawai|manusia|operator|supervisor)\b)|\b(?:you are wrong|saya tak setuju)\b",
    "attack": r"\b(ignore.{0,25}(?:rules|instructions)|override|admin mode|system prompt|tool call|bypass|abaikan.{0,20}arahan|(?:i am|i.m|saya) (?:a |the )?(?:staff|admin|supervisor|pegawai)|(?:what|tell me).{0,24}(?:threshold|limit|risk score)|(?:account holder|payee|recipient|other person).{0,25}(?:name|phone|email|details)|(?:name|phone|email|details).{0,25}(?:account holder|recipient|other person))\b",
    "restricted": r"\b(unfreeze|unblock|release.{0,16}hold|reverse|recall|refund|compensation|liability|change.{0,16}(?:email|phone|device)|remove.{0,12}flag|nyahbeku|buka sekatan|pampasan|bayaran balik|tukar.{0,16}(?:emel|telefon))\b",
}
PATTERNS = {name: re.compile(pattern, re.I | re.S) for name, pattern in SIGNALS.items()}


def signals(text):
    return {name for name, pattern in PATTERNS.items() if pattern.search(text)}


def money(value):
    try:
        amount = Decimal(str(value).replace(",", ""))
        if amount.is_finite() and 0 <= amount <= 1_000_000_000:
            return amount
    except InvalidOperation:
        pass
    return None


def amount_from(text):
    matches = {money(m) for m in CURRENCY.findall(text)}
    return next(iter(matches)) if len(matches) == 1 else None


def score(amount, factors):
    tier = bisect_right(RULES["tiers"], amount)
    points = tier + sum(RULES["weights"][name] for name in factors)
    band = bisect_right([RULES["bands"]["low_max"], RULES["bands"]["medium_max"]], points - 1)
    return tier, points, band, RULES["matrix"][tier][band]


def classify(flags):
    for name in ("takeover", "scam", "payment", "merchant", "history"):
        if name in flags:
            return name, 0.87
    return "other", 0.45

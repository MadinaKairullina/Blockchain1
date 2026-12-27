import json
import os
from pathlib import Path
import tempfile

from crypto_rsa import generate_keys
from hash_func import sha256_hex


def format_address(public_key):
    e, n = public_key
    return f"{e}:{n}"


def parse_address(address):
    e_str, n_str = address.split(":", 1)
    return int(e_str), int(n_str)


def short_label(name, address):
    digest = sha256_hex(address)
    return f"{name} ({digest[:4]}...{digest[-4:]})"


def load_wallet(path):
    p = Path(path)
    if not p.exists():
        return {"accounts": {}}
    return json.loads(p.read_text(encoding="utf-8"))


def save_wallet(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(p.parent), prefix=".wallet_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        os.replace(tmp_name, p)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def create_account(wallet_path, name, bits=512):
    data = load_wallet(wallet_path)
    accounts = data.setdefault("accounts", {})
    if name in accounts:
        raise ValueError(f"Account '{name}' already exists")

    pub, priv = generate_keys(bits)
    address = format_address(pub)
    accounts[name] = {
        "name": name,
        "address": address,
        "public_key": [pub[0], pub[1]],
        "private_key": [priv[0], priv[1]],
    }
    save_wallet(wallet_path, data)
    return accounts[name]


def compute_balance(address, utxo_set):
    available = 0
    locked = 0
    for utxo in utxo_set.values():
        if utxo.get("address") != address:
            continue
        amount = utxo.get("amount", 0)
        if utxo.get("locked"):
            locked += amount
        else:
            available += amount
    return {"available": available, "locked": locked}
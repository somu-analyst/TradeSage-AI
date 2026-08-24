# Phase 0 — prove it's possible

**Goal:** find out whether a datacenter IP can still get option chains. Nothing else in this
project matters until that is answered.

**Time:** ~45 minutes, most of it Oracle's signup. **Cost:** £0.

**You need:** an email, a phone number, and a credit card (Oracle verifies identity with it
and does not charge the Always Free tier).

---

## 1 · Create the Oracle Cloud account

1. Go to <https://signup.oraclecloud.com>
2. **Choose your home region carefully — it cannot be changed later.** Pick one physically
   near you with known ARM capacity. UK South (London) and Germany Central (Frankfurt) are
   usually fine from Europe.
3. Complete card verification. You may see a temporary ~£1 authorisation; it is reversed.
4. When the account is ready, sign in to the console.

> **Do not upgrade to Pay As You Go.** Staying on Always Free is what keeps this at zero.

## 2 · Create the VM

Console → **Compute → Instances → Create instance**.

| Field | Value |
|---|---|
| Image | **Ubuntu 22.04** (or 24.04) |
| Shape | **Ampere · VM.Standard.A1.Flex** ← must be Ampere, this is the ARM free tier |
| OCPUs / RAM | **2 OCPU / 12 GB** (within Always Free) |
| Boot volume | 100 GB (free allowance is 200 GB total) |
| SSH keys | **Generate a key pair and download the private key** — you cannot get it later |

Confirm each shape shows the **"Always Free eligible"** label before creating.

### If you see "Out of host capacity"

Expected on the free ARM tier — it is in demand, not a fault with your account.

- Try a **different availability domain** in the same region (AD-1, AD-2, AD-3)
- Ask for **1 OCPU / 6 GB** instead of 2/12 — smaller requests get placed more often
- Retry at a different time of day; capacity frees up in waves

## 3 · Open the network path

While the instance is provisioning, note its **public IP**.

For this phase you need nothing inbound but SSH — outbound is what we're testing, and that
is open by default. Ports for the web app come in Phase 2.

## 4 · Connect

```bash
chmod 400 ~/Downloads/ssh-key-*.key
ssh -i ~/Downloads/ssh-key-*.key ubuntu@<PUBLIC_IP>
```

On Windows, use the same command in PowerShell or Git Bash. Accept the host fingerprint
prompt on first connect.

## 5 · Install what the probe needs

```bash
sudo apt update && sudo apt install -y python3-pip
pip3 install curl_cffi requests certifi
```

`curl_cffi` matters: it gives the request a **browser TLS fingerprint**. Without it the
request is obviously automated and gets rejected far more often — a failure on plain
`requests` would not be a fair test.

## 6 · Copy the probe across

From your laptop:

```bash
scp -i ~/Downloads/ssh-key-*.key \
  "C:/Users/srini/Options_chain_data/TradeOps_Web/chain_probe.py" \
  ubuntu@<PUBLIC_IP>:~/
```

Or just open `chain_probe.py`, copy it, and paste into `nano chain_probe.py` on the VM.

## 7 · Run it

```bash
python3 chain_probe.py; echo "exit=$?"
```

---

## Reading the result

The probe prints the host type and public IP first, so you can confirm it is really testing
a datacenter address.

| Verdict | Meaning | Next |
|---|---|---|
| **GATE PASSED** + *"This host IS a cloud VM"* | Chains come back from a datacenter IP. | **Phase 1.** Send me the output. |
| **PARTIAL** | Some tickers returned. Likely throttling, not a block. | Re-run in 10 minutes before concluding. |
| **INCONCLUSIVE — TLS** | A certificate problem on the host, **not** a block. | `pip3 install certifi` and re-run. Never read this as a failure. |
| **GATE FAILED** | Requests reached CBOE and were refused. | The probe prints three things to try. Send me the output before we abandon anything. |

> **The TLS distinction is deliberate.** On the laptop this probe first reported 0/5 — which
> looked exactly like a block, but was Avast intercepting HTTPS locally. Reporting a
> certificate error as a block would have killed the project over an antivirus setting, so
> the probe now separates the two and never fails the gate on a TLS error.

## What "passed" looks like

```
  host      : Oracle Cloud
  public IP : 141.147.x.x
  client    : curl_cffi (browser fingerprint)
  [ OK ] SPY    13,410 contracts  spot     765.72    0.7s
  [ OK ] AAPL    3,404 contracts  spot     309.69    0.3s
  ...
  5/5 tickers · 29,258 contracts total

  GATE PASSED — chains come back from this host.
  This host IS a cloud VM, so the result is authoritative.
```

That is Phase 0 complete. Send me the output and I will start Phase 1.

---

## If it fails

Don't delete the VM. A block is not necessarily the end:

1. **Different region** — blocks are per IP range, so another region may be clear.
2. **OpenBB primary path** — `pip3 install openbb` and try that endpoint; it is a different
   route to the same data.
3. **Split the system** — keep the nightly capture on the laptop where the residential IP
   works, sync the database up, and host only the web app. Less elegant, still gets you the
   always-on dashboard and multi-user access.

Option 3 means the project survives even in the worst case — which is exactly why this test
comes before any building.

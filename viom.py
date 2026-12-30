#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VIOM - أداة إخفاء واستخراج كود داخل صور"""

import argparse
import getpass
import shutil
import subprocess
import sys
from pathlib import Path

G = "\033[0;32m"; R = "\033[0;31m"; Y = "\033[1;33m"; C = "\033[0m"

BANNER = f"""{G}
__     __   ___     ___     __  __
\\ \\   / /  |_ _|   / _ \\   |  \\/  |
 \\ \\ / /    | |   | | | |  | |\\/| |
  \\ V /     | |   | |_| |  | |  | |
   \\_/     |___|   \\___/   |_|  |_|
{C}   Code Hider Tool v1.0{Y}
========================================{C}
"""

def die(msg):
    print(f"{R}[-] {msg}{C}")
    sys.exit(1)

def is_image(path):
    if shutil.which("file"):
        r = subprocess.run(["file", "-b", "--mime-type", str(path)],
                           capture_output=True, text=True)
        return r.stdout.strip().startswith("image/")
    return path.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp")

def validate_image(image):
    if not image.exists():
        die(f"الصورة مش موجودة: {image}")
    if not is_image(image):
        die(f"الملف ده مش صورة: {image}")

def write_code_to_file(prompt_msg):
    """ياخد الكود من المستخدم سطر سطر لحد ما يكتب END"""
    print(f"{Y}[+] {prompt_msg} (اكتب END في سطر لوحده للخلص):{C}")
    lines = []
    while True:
        try:
            line = input("> ")
        except EOFError:
            break
        if line.strip() == "END":
            break
        lines.append(line)
    code = "\n".join(lines)
    if not code.strip():
        die("مفيش كود اتكتب!")
    tmp = Path("/tmp/viom_payload.tmp")
    tmp.write_text(code)
    return tmp

def hide_steghide(image, payload, output, password=""):
    if not shutil.which("steghide"):
        die("steghide مش منصب: sudo apt install steghide")
    cmd = ["steghide", "embed", "-cf", str(image), "-ef", str(payload),
           "-p", password, "-sf", str(output)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        die(f"steghide فشل: {r.stderr.strip()}")

def hide_append(data_image, payload, output):
    shutil.copy(data_image, output)
    with open(output, "ab") as out, open(payload, "rb") as pay:
        out.write(pay.read())

def extract_steghide(image, password, out_dir):
    if not shutil.which("steghide"):
        return None
    out_file = Path(out_dir) / "extracted_payload"
    r = subprocess.run(["steghide", "extract", "-sf", str(image),
                        "-xf", str(out_file), "-p", password],
                       capture_output=True, text=True)
    return out_file if r.returncode == 0 else None

def extract_append(image, out_dir):
    data = Path(image).read_bytes()
    marker = b"IEND\xae\x42\x60\x82" if data[:8] == b"\x89PNG\r\n\x1a\n" else b"\xff\xd9"
    idx = data.find(marker)
    if idx == -1:
        return None
    payload = data[idx + len(marker):]
    if not payload:
        return None
    out_file = Path(out_dir) / "extracted_payload"
    out_file.write_bytes(payload)
    return out_file

def do_extract(image, out_dir, password=""):
    result = extract_steghide(image, password, out_dir)
    if result is None:
        result = extract_append(image, out_dir)
    if result is None:
        die("مفيش داتا مخفية أو باسورد غلط")
    return result

# ================= الوضع التفاعلي =================
def interactive():
    print(BANNER)
    action = input(f"{Y}عاوز تخفي (1) ولا تستخرج (2)؟ [1/2]: {C}").strip() or "1"

    if action == "1":
        payload = write_code_to_file("اكتب الكود اللي عاوز تخفيه")
        image = Path(input(f"{Y}[+] مسار الصورة: {C}").strip().strip('"'))
        validate_image(image)

        print(f"{Y}[+] طريقة الإخفاء:{C}")
        print("  1) steghide (مشفرة بباسورد - jpg/bmp)")
        print("  2) لصق في آخر الصورة (أي نوع)")
        method = input("> ").strip() or "2"

        out_name = input(f"{Y}[+] اسم ملف الخرج [hidden{image.suffix}]: {C}").strip().strip('"')
        output = Path(out_name) if out_name else image.parent / f"hidden{image.suffix}"
        if not output.is_absolute():
            output = image.parent / output

        password = ""
        if method == "1":
            password = getpass.getpass(f"{Y}[+] باسورد (Enter = من غير): {C}")

        print(f"{Y}[*] جاري الإخفاء...{C}")
        if method == "1":
            hide_steghide(image, payload, output, password)
        else:
            hide_append(image, payload, output)

        size = output.stat().st_size / 1024
        print(f"\n{G}[+] تم بنجاح! الملف: {output} ({size:.1f} KB){C}")
        print(f"{G}    للاستخراج: viom extract -i {output}{C}")
        payload.unlink()
    else:
        image = Path(input(f"{Y}[+] مسار الصورة: {C}").strip().strip('"'))
        validate_image
        password = input(f"{Y}[+] باسورد لو steghide (Enter لو مش متأكد): {C}")
        out_dir = Path(input(f"{Y}[+] فولدر الاستخراج [./]: {C}").strip() or ".")
        out_dir.mkdir(exist_ok=True)

        print(f"{Y}[*] جاري الاستخراج...{C}")
        result = do_extract(image, out_dir, password)
        print(f"\n{G}[+] تم! الكود في: {result}{C}")
        print(f"{G}--- المحتوى ---{C}")
        print(result.read_text(errors="replace"))

# ================= CLI mode =================
def main():
    try:
        run()
    except (KeyboardInterrupt, EOFError):
        print(f"\n{Y}[!] تم الخروج{C}")
        sys.exit(130)

def run():
    parser = argparse.ArgumentParser(
        prog="viom",
        description="VIOM - إخفاء واستخراج كود داخل صور",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd")

    p_hide = sub.add_parser("hide", help="إخفاء كود في صورة")
    p_hide.add_argument("-i", "--image", required=True, help="مسار الصورة")
    p_hide.add_argument("-c", "--code", help="الكود كنص مباشر")
    p_hide.add_argument("-f", "--file", help="ملف فيه الكود")
    p_hide.add_argument("-o", "--output", help="اسم ملف الخرج")
    p_hide.add_argument("-p", "--password", default="", help="باسورد (steghide)")
    p_hide.add_argument("-m", "--method", choices=["steghide", "append"],
                        default="append", help="طريقة الإخفاء")

    p_ext = sub.add_parser("extract", help="استخراج كود من صورة")
    p_ext.add_argument("-i", "--image", required=True, help="مسار الصورة")
    p_ext.add_argument("-p", "--password", default="", help="باسورد steghide")
    p_ext.add_argument("-d", "--dir", default=".", help="فولدر الاستخراج")

    args = parser.parse_args()

    if not args.cmd:
        interactive()
        return

    if args.cmd == "hide":
        image = Path(args.image)
        validate_image(image)
        if args.code:
            payload = Path("/tmp/viom_payload.tmp")
            payload.write_text(args.code)
        elif args.file:
            if not Path(args.file).exists():
                die(f"ملف الكود مش موجود: {args.file}")
            payload = Path(args.file)
        else:
            payload = write_code_to_file("اكتب الكود")

        output = Path(args.output) if args.output else image.parent / f"hidden{image.suffix}"
        if not output.is_absolute():
            output = image.parent / output

        if args.method == "steghide":
            hide_steghide(image, payload, output, args.password)
        else:
            hide_append(image, payload, output)
        print(f"{G}[+] تم! الملف: {output}{C}")

    elif args.cmd == "extract":
        image = Path(args.image)
        validate_image(image)
       
        result = do_extract(image, args.dir, args.password)
        print(f"{G}[+] تم! الكود في: {result}{C}")

if __name__ == "__main__":
    main()

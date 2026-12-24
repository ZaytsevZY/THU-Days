#!/bin/sh
set -eu
cd "$(dirname "$0")"

# Use a private fallback binary without editing PATH or shell startup files.
version=0.14.0
runtime=.thu-days
uv="$runtime/uv-$version"
if [ ! -x "$uv" ] && command -v uv >/dev/null 2>&1; then
    uv=uv
fi

if [ "$uv" != uv ] && [ ! -x "$uv" ]; then
    case "$(uname -s)-$(uname -m)" in
        Darwin-arm64)
            target=aarch64-apple-darwin
            sha=9f29a3f22aff771cb5695eb5e3f77e359177e6d09ea0278b0aa3928ec6b63fb1 ;;
        Darwin-x86_64)
            target=x86_64-apple-darwin
            sha=07fdb9ee2c47f75a690aa112499a47795d16f4d4c6003e1fb039d129a7f75f45 ;;
        Linux-x86_64)
            target=x86_64-unknown-linux-musl
            sha=faea6f7a44be208b108a0356a889cad02491e558920276c8622cf8c9d2caca08 ;;
        Linux-aarch64)
            target=aarch64-unknown-linux-musl
            sha=b2e6fd5c9810c7a510850c23d53b673c46c38cbdf88c20c20a4e2f2fcc6c699c ;;
        *) echo "暂不支持此系统的自动安装。" >&2; exit 1 ;;
    esac
    echo "首次启动，正在下载 uv…"
    mkdir -p "$runtime"
    tmp=$(mktemp -d "$runtime/setup.XXXXXX")
    trap 'rm -f "$tmp/uv.tar.gz" "$tmp/uv"; rmdir "$tmp"' EXIT
    url="https://github.com/astral-sh/uv/releases/download/$version/uv-$target.tar.gz"
    if command -v curl >/dev/null 2>&1; then
        curl -fL --retry 3 --connect-timeout 20 -o "$tmp/uv.tar.gz" "$url"
    else
        wget -O "$tmp/uv.tar.gz" "$url"
    fi
    if command -v sha256sum >/dev/null 2>&1; then
        hash=$(sha256sum "$tmp/uv.tar.gz")
    else
        hash=$(shasum -a 256 "$tmp/uv.tar.gz")
    fi
    if [ "${hash%% *}" != "$sha" ]; then
        echo "uv 下载校验失败，请重新运行启动脚本。" >&2
        exit 1
    fi
    tar -xzf "$tmp/uv.tar.gz" --strip-components=1 -C "$tmp" "uv-$target/uv"
    mv "$tmp/uv" "$uv"
    rm "$tmp/uv.tar.gz"
    rmdir "$tmp"
    trap - EXIT
fi

python="$runtime/venv/bin/python"
if [ ! -x "$python" ]; then
    echo "正在准备 Python 3.12，缺少时会自动下载…"
    "$uv" venv --python 3.12 "$runtime/venv"
fi
"$uv" pip install --python "$python" -r requirements.txt
exec "$python" run.py --open

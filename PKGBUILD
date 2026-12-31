# Maintainer: LucianoSKz <119303862+LucianoSKz@users.noreply.github.com>

pkgname=helium-browser
pkgver=0.23.4.1
pkgrel=2
pkgdesc="Private, fast, and honest web browser based on Chromium (Arch/CachyOS source build)"
arch=('x86_64')
url="https://github.com/imputnet/helium-linux"
license=('GPL-3.0-only' 'BSD-3-Clause')
depends=(
  'alsa-lib'
  'at-spi2-core'
  'cairo'
  'dbus'
  'expat'
  'glib2'
  'glibc'
  'gtk3'
  'hicolor-icon-theme'
  'libcups'
  'libffi'
  'libgcc'
  'libgcrypt'
  'libpulse'
  'libstdc++'
  'libva'
  'libx11'
  'libxcb'
  'libxcomposite'
  'libxdamage'
  'libxext'
  'libxfixes'
  'libxkbcommon'
  'libxrandr'
  'libxss'
  'mesa'
  'nspr'
  'nss'
  'pango'
  'pciutils'
  'systemd'
  'systemd-libs'
  'ttf-liberation'
  'xdg-utils'
  'zlib'
)
makedepends=(
  'bison'
  'curl'
  'desktop-file-utils'
  'ffmpeg'
  'flac'
  'flex'
  'git'
  'glew'
  'glu'
  'gsettings-desktop-schemas'
  'hunspell'
  'imagemagick'
  'jsoncpp'
  'krb5'
  'lcms2'
  'libcap'
  'libdrm'
  'libelf'
  'libevent'
  'libexif'
  'libglvnd'
  'libjpeg-turbo'
  'libpng'
  'libusb'
  'libvpx'
  'libwebp'
  'libxshmfence'
  'libxslt'
  'libxt'
  'libxtst'
  'minizip'
  'openjpeg2'
  'opus'
  'pam'
  'pipewire'
  'python'
  'python-jinja'
  'python-pillow'
  'python-requests'
  'python-setuptools'
  'qt5-base'
  're2'
  'rsync'
  'snappy'
  'speech-dispatcher'
  'unzip'
  'util-linux-libs'
  'xcb-proto'
  'xz'
  'yasm'
  'zip'
  'zstd'
)
optdepends=(
  'kdialog: Native dialogs in Plasma'
  'kwallet: Password storage backend in KDE'
  'org.freedesktop.secrets: Password storage backend'
  'pipewire: WebRTC desktop sharing under Wayland'
  'qt5-base: Qt 5 integration'
  'qt6-base: Qt 6 integration'
  'upower: Battery status API support'
)
conflicts=('helium-browser-bin' 'helium-browser-beta-bin')
provides=('helium-browser')
options=('!buildflags' '!debug' '!emptydirs' '!lto' '!makeflags')
source=()
sha256sums=()

pkgver() {
  cd "$startdir"
  python3 helium-chromium/utils/helium_version.py \
    --tree helium-chromium \
    --platform-tree . \
    --print
}

build() {
  cd "$startdir"

  # CI restores an already compiled tree before calling makepkg to package it.
  if [[ "${HELIUM_PREBUILT:-0}" == 1 || -f "$startdir/build/.prebuilt" ]]; then
    return 0
  fi

  export ARCH=x86_64
  bash scripts/build.sh --pgo
}

package() {
  cd "$startdir"

  local _out="$startdir/build/src/out/Default"
  local _appdir="$pkgdir/opt/helium"
  local _file

  install -d "$_appdir/locales"

  while IFS= read -r _file; do
    [[ -n $_file ]] || continue
    cp -a "$_out/$_file" "$_appdir/"
  done < package/runtime-files.txt

  cp -a "$_out"/locales/*.pak "$_appdir/locales/"
  install -Dm755 package/helium-wrapper.sh "$_appdir/helium-wrapper"
  sed -i 's/^export CHROME_VERSION_EXTRA=.*/export CHROME_VERSION_EXTRA="Arch Linux"/' "$_appdir/helium-wrapper"
  ln -s helium "$_appdir/chrome"

  install -Dm644 package/helium.desktop "$pkgdir/usr/share/applications/helium.desktop"
  install -Dm644 "$_appdir/product_logo_256.png" "$pkgdir/usr/share/icons/hicolor/256x256/apps/helium.png"
  install -Dm644 package/net.imput.helium.metainfo.xml "$pkgdir/usr/share/metainfo/net.imput.helium.metainfo.xml"
  install -Dm644 package/apparmor.cfg "$_appdir/apparmor.cfg"
  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
  install -Dm644 LICENSE.ungoogled_chromium "$pkgdir/usr/share/licenses/$pkgname/LICENSE.ungoogled_chromium"

  install -dm755 "$pkgdir/usr/bin"
  ln -s /opt/helium/helium-wrapper "$pkgdir/usr/bin/helium"
}

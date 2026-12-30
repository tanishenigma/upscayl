# From blood/packaging, after ./build.sh:
#   rpmbuild -bb rpm/upscayl-blood.spec --define "_sourcedir $PWD/dist" --define "_topdir $PWD/dist/rpm"
Name:           upscayl-blood
Version:        0.1.0
Release:        1
Summary:        AI image upscaler (Blood port of Upscayl)
License:        AGPL-3.0-only
URL:            https://upscayl.org
Source0:        %{name}-%{version}-linux-x86_64.tar.zst
ExclusiveArch:  x86_64
BuildRequires:  zstd

# Prebuilt binaries: do not strip or rewrite them.
%global debug_package %{nil}
%global __os_install_post %{nil}
# wgpu-native is bundled under the app's own lib directory.
%global __requires_exclude ^libwgpu_native\\.so.*$
%global __provides_exclude ^libwgpu_native\\.so.*$
Requires:       vulkan-loader
Requires:       curl
Recommends:     libsecret
Recommends:     xdg-utils
Recommends:     wl-clipboard
Recommends:     zenity
Recommends:     unzip
Recommends:     xdg-desktop-portal
Recommends:     perl-Image-ExifTool

%description
Upscales images with Real-ESRGAN models through Vulkan.

%prep
%setup -q -n %{name}-%{version}-linux-x86_64

%install
mkdir -p %{buildroot}
cp -a usr %{buildroot}/usr

%files
%{_bindir}/upscayl-blood
%{_prefix}/lib/upscayl-blood
%{_datadir}/applications/org.upscayl.UpscaylBlood.desktop
%{_datadir}/metainfo/org.upscayl.UpscaylBlood.metainfo.xml
%{_datadir}/icons/hicolor/*/apps/org.upscayl.UpscaylBlood.png
%{_datadir}/upscayl-blood
%license %{_datadir}/licenses/upscayl-blood

include $(TOPDIR)/rules.mk

PKG_NAME:=mihomo-meta
PKG_VERSION:=1.19.35
PKG_RELEASE:=1
PKG_ARCH_DEPENDS:=aarch64
PKG_LICENSE:=GPL-3.0

include $(INCLUDE_DIR)/package.mk

define Package/mihomo-meta
  SECTION:=net
  CATEGORY:=Network
  TITLE:=mihomo core (prebuilt aarch64)
  URL:=https://github.com/MetaCubeX/mihomo
  DEPENDS:=+ca-bundle +ip-full +kmod-inet-diag +kmod-tun
  PROVIDES:=mihomo
  CONFLICTS:=mihomo-alpha
endef

define Package/mihomo-meta/description
 Prebuilt mihomo core, cross-built from v1.19.35 with with_gvisor.
endef

define Build/Compile
endef

define Package/mihomo-meta/install
	$(INSTALL_DIR) $(1)/usr/bin $(1)/usr/libexec
	$(INSTALL_BIN) $(CURDIR)/files/mihomo $(1)/usr/bin/mihomo
	ln -sf ../bin/mihomo $(1)/usr/libexec/mihomo
endef

$(eval $(call BuildPackage,mihomo-meta))

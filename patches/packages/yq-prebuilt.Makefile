include $(TOPDIR)/rules.mk

PKG_NAME:=yq-prebuilt
PKG_VERSION:=4.54.1
PKG_RELEASE:=1
PKG_ARCH_DEPENDS:=aarch64
PKG_LICENSE:=MIT

include $(INCLUDE_DIR)/package.mk

define Package/yq-prebuilt
  SECTION:=utils
  CATEGORY:=Utilities
  TITLE:=yq YAML processor (prebuilt aarch64)
  URL:=https://github.com/mikefarah/yq
  DEPENDS:=+ca-bundle
  PROVIDES:=yq
endef

define Package/yq-prebuilt/description
 Prebuilt yq, cross-built from v4.54.1.
endef

define Build/Compile
endef

define Package/yq-prebuilt/install
	$(INSTALL_DIR) $(1)/usr/bin
	$(INSTALL_BIN) $(CURDIR)/files/yq $(1)/usr/bin/yq
endef

$(eval $(call BuildPackage,yq-prebuilt))

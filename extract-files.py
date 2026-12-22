#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.fixups_lib import (
    lib_fixups,
    lib_fixups_user_type,
)
from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)

namespace_imports = [
    'device/motorola/sm8845-common',
    'hardware/qcom-caf/sm8850',
    'hardware/qcom-caf/wlan',
    'hardware/motorola',
    'vendor/qcom/opensource/commonsys-intf/display',
    'vendor/qcom/opensource/commonsys/display',
    'vendor/qcom/opensource/dataservices',
    'vendor/qcom/opensource/display',
]


def lib_fixup_vendor_suffix(lib: str, partition: str, *args, **kwargs):
    return f'{lib}_{partition}' if partition == 'vendor' else None


lib_fixups: lib_fixups_user_type = {
    **lib_fixups,
    (
        'com.qualcomm.qti.dpm.api@1.0',
        'vendor.qti.diaghal@1.0',
        'vendor.qti.hardware.dpmservice@1.0',
        'vendor.qti.hardware.dpmservice@1.1',
        'vendor.qti.hardware.qccsyshal@1.0',
        'vendor.qti.hardware.qccsyshal@1.1',
        'vendor.qti.hardware.qccsyshal@1.2',
        'vendor.qti.hardware.qccvndhal@1.0',
        'vendor.qti.hardware.wifidisplaysession@1.0',
        'vendor.qti.imsrtpservice@3.0',
        'vendor.qti.imsrtpservice@3.1',
    ): lib_fixup_vendor_suffix,
}

blob_fixups: blob_fixups_user_type = {
    # Built against audio.core-V3, which reexports audio.common-V4; the in-tree
    # QTI audio HAL builds audio.core-V4 (audio.common-V5), and two versions of
    # audio.common cannot meet in one module.
    'vendor/lib64/libqtigefar.so': blob_fixup()
        .replace_needed('android.hardware.audio.core-V3-ndk.so', 'android.hardware.audio.core-V4-ndk.so')
        .replace_needed('android.media.audio.common.types-V4-ndk.so', 'android.media.audio.common.types-V5-ndk.so'),
    # Only link media.c2-V1, while the tree's libcodec2_aidl_noisurface builds
    # media.c2-V2; a module cannot carry both generations.
    (
        'vendor/bin/hw/vendor.qti.media.c2@1.0-service',
        'vendor/bin/hw/vendor.qti.media.c2audio@1.0-service',
    ): blob_fixup()
        .replace_needed('android.hardware.media.c2-V1-ndk.so', 'android.hardware.media.c2-V2-ndk.so'),
    'system/framework/WfdCommon.jar': blob_fixup()
        .apktool_patch('blob-patches/WfdCommon.patch'),
    'system_ext/etc/permissions/moto-telephony.xml': blob_fixup()
        .regex_replace('/system/', '/system_ext/'),
    'system_ext/lib64/libwfdservice.so': blob_fixup()
        .replace_needed('android.media.audio.common.types-V4-cpp.so', 'android.media.audio.common.types-V5-cpp.so'),
    'system_ext/priv-app/ims/ims.apk': blob_fixup()
        .apktool_patch('ims-patches'),
    # init.mmi.rc turns zram on itself once ro.vendor.zram.swapon is true, so
    # the memory script must skip its own zram setup then, as it does on stock
    # when zram comes from the fstab.
    (
        'vendor/bin/init.kernel.post_boot.sh',
        'vendor/bin/init.kernel.post_boot-memory.sh',
    ): blob_fixup()
        .regex_replace('ro.boot.using_zram_from_fstab', 'ro.vendor.zram.swapon'),
    'vendor/etc/init/init.vendor.wlan.rc': blob_fixup()
        .regex_replace(r'\nservice wifi_qos_daemon[\s\S]*', '\n'),
    'vendor/etc/sensors/hals.conf': blob_fixup()
        .add_line_if_missing('sensors.moto_ext.so'),
    'vendor/etc/seccomp_policy/qwesd@2.0.policy': blob_fixup()
        .add_line_if_missing('pipe2: 1'),
    'vendor/etc/public.libraries.txt': blob_fixup()
        .regex_replace('libqti-perfd-client.so\n', ''),
    # The stock vendor partition is Android 16, and its libtinyxml2 exports the
    # same symbols as hardware/lineage/compat's libtinyxml2-v36. The source
    # libtinyxml2 is a newer ABI, and v34 has a 4K-aligned LOAD segment that
    # fails check_elf_file on a 16K page-size target.
    (
        'vendor/bin/hw/motorola.hardware.sensorext-service',
        'vendor/lib64/libdpps.so',
        'vendor/lib64/libsnapdragoncolor-manager.so',
        'vendor/lib64/soundfx/libquasar.so',
    ): blob_fixup()
        .replace_needed('libtinyxml2.so', 'libtinyxml2-v36.so'),
    # Need the LHDC v5 types that only stock's bluetooth.audio V2 exports. The
    # source V2 is vendor_available, so a same-named prebuilt cannot replace it
    # ("partition is different") and the same file name clashes in kati; stock's
    # copy ships as vendor.qti.hardware.bluetooth.audio-V2-ndk-moto.so.
    ('vendor/lib64/btaudio_offload_if.so', 'vendor/lib64/libbluetooth_audio_session_aidl_qti.so'): blob_fixup()
        .replace_needed('vendor.qti.hardware.bluetooth.audio-V2-ndk.so', 'vendor.qti.hardware.bluetooth.audio-V2-ndk-moto.so'),
    # ASensorManager_getCurInstance exists only in stock's libsensorndkbridge.
    # The source module is what the rest of the tree links, so stock's copy
    # ships as libsensorndkbridge-moto.so and only libmdmcutback (in the RIL and
    # qmi_motext_hook) uses it, one bridge instance per process.
    'vendor/lib64/libmdmcutback.so': blob_fixup()
        .replace_needed('libsensorndkbridge.so', 'libsensorndkbridge-moto.so'),
    # libgralloctypes (in-tree) builds graphics.common-V7.
    'vendor/lib64/libqcodec2_core.so': blob_fixup()
        .add_needed('libcodec2_shim.so')
        .replace_needed('android.hardware.graphics.common-V5-ndk.so', 'android.hardware.graphics.common-V7-ndk.so'),
    # The stock blob carries the generic runtime's soname, but the QNN build
    # links it by the _qnn name; without this the fix lives only in the vendor
    # checkout and a re-extract reverts it.
    # The stock fragment declares android.hardware.media.c2 without a version,
    # which defaults to 1, but the service links media.c2-V2-ndk; without the
    # bump servicemanager refuses the registration and every HW codec is gone.
    'vendor/etc/vintf/manifest/c2_manifest_vendor.xml': blob_fixup()
        .regex_replace(r'(\s*)(<name>android\.hardware\.media\.c2</name>)(?:\s*<version>\d+</version>)?', r'\1\2\1<version>2</version>'),
    'vendor/lib64/libhta_hexagon_runtime_qnn.so': blob_fixup()
        .fix_soname(),
    'vendor/lib64/sensors.moto.so': blob_fixup()
        .add_needed('libbase_shim.so'),
    'vendor/lib64/vendor.libdpmframework.so': blob_fixup()
        .add_needed('libhidlbase_shim.so'),
}  # fmt: skip

module = ExtractUtilsModule(
    'sm8845-common',
    'motorola',
    blob_fixups=blob_fixups,
    lib_fixups=lib_fixups,
    namespace_imports=namespace_imports,
)

if __name__ == '__main__':
    utils = ExtractUtils.device(module)
    utils.run()

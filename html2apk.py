#!/usr/bin/env python3
"""html2apk - bungkus file/folder HTML jadi APK Android (WebView).

Pemakaian:
  python html2apk.py index.html --name "Aplikasiku" --package com.contoh.app
  python html2apk.py ./folder_web --name "Aplikasiku"

Syarat: JDK 17, Android SDK (ANDROID_HOME), dan Gradle 8+ di PATH.
Tanpa Gradle, script tetap membuat project yang bisa dibuka di Android Studio.
"""
import argparse, os, re, shutil, subprocess, sys
from xml.sax.saxutils import escape

MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET"/>
    <application android:label="__NAME__"
        android:icon="@android:drawable/sym_def_app_icon"
        android:usesCleartextTraffic="true"
        android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
        <activity android:name=".MainActivity" android:exported="true"
            android:configChanges="orientation|screenSize|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>
    </application>
</manifest>
"""

ACTIVITY = """package __PKG__;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

public class MainActivity extends Activity {
    private WebView web;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        setContentView(web);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.setWebViewClient(new WebViewClient());
        web.loadUrl("file:///android_asset/www/index.html");
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else super.onBackPressed();
    }
}
"""

SETTINGS = """pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositories { google(); mavenCentral() } }
rootProject.name = "html2apk"
include ':app'
"""

ROOT_GRADLE = "plugins { id 'com.android.application' version '8.1.4' apply false }\n"

APP_GRADLE = """plugins { id 'com.android.application' }
android {
    namespace '__PKG__'
    compileSdk 34
    defaultConfig {
        applicationId '__PKG__'
        minSdk 21
        targetSdk 34
        versionCode 1
        versionName '1.0'
    }
}
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    p = argparse.ArgumentParser(description="HTML to APK")
    p.add_argument("source", help="file .html atau folder berisi index.html")
    p.add_argument("--name", default="MyApp", help="nama aplikasi")
    p.add_argument("--package", default="com.example.myapp", help="package id")
    p.add_argument("--out", default="output", help="folder hasil")
    a = p.parse_args()

    if not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", a.package):
        sys.exit("Package tidak valid. Contoh: com.contoh.app (huruf kecil)")

    proj = os.path.join(a.out, "project")
    shutil.rmtree(proj, ignore_errors=True)
    www = os.path.join(proj, "app/src/main/assets/www")

    if os.path.isdir(a.source):
        if not os.path.exists(os.path.join(a.source, "index.html")):
            sys.exit("Folder harus berisi index.html")
        shutil.copytree(a.source, www)
    elif os.path.isfile(a.source):
        os.makedirs(www)
        shutil.copy(a.source, os.path.join(www, "index.html"))
    else:
        sys.exit("Sumber tidak ditemukan: " + a.source)

    sub = lambda t: t.replace("__PKG__", a.package).replace("__NAME__", escape(a.name))
    write(os.path.join(proj, "settings.gradle"), SETTINGS)
    write(os.path.join(proj, "build.gradle"), ROOT_GRADLE)
    write(os.path.join(proj, "gradle.properties"), "org.gradle.jvmargs=-Xmx2g\n")
    write(os.path.join(proj, "app/build.gradle"), sub(APP_GRADLE))
    write(os.path.join(proj, "app/src/main/AndroidManifest.xml"), sub(MANIFEST))
    write(os.path.join(proj, "app/src/main/java", *a.package.split("."), "MainActivity.java"),
          sub(ACTIVITY))
    print("Project dibuat di:", proj)

    if not shutil.which("gradle"):
        print("Gradle tidak ditemukan. Buka folder project di Android Studio,")
        print("lalu Build > Build APK(s).")
        return
    r = subprocess.run(["gradle", "-p", proj, "assembleDebug"])
    apk = os.path.join(proj, "app/build/outputs/apk/debug/app-debug.apk")
    if r.returncode == 0 and os.path.exists(apk):
        dest = os.path.join(a.out, re.sub(r"\W+", "_", a.name) + ".apk")
        shutil.copy(apk, dest)
        print("Berhasil! APK:", dest)
    else:
        sys.exit("Build gagal. Cek JDK 17, ANDROID_HOME, dan versi Gradle (8+).")


if __name__ == "__main__":
    main()

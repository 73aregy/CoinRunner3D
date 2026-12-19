# Building CoinRunner3D

## المتطلبات

- Defold **1.14.2** للبناء المثبّت في CI.
- Java **25** لتشغيل Bob.
- Android `target_sdk_version = 36`؛ Google Play يشترط API 36 أو أعلى للتطبيقات الجديدة والتحديثات ابتداءً من 31 أغسطس 2026.
- لا توجد مكتبات Lua خارجية أو Native Extensions وقت التشغيل.
- إعادة توليد الصور فقط تحتاج `Pillow==12.3.0` من `tools/requirements-assets.txt`؛ هذه أداة تطوير وليست تبعية للعبة.

## GitHub Actions

### التحقق

Workflow **Validate** يعمل عند Push إلى `main` أو `master`، وعند Pull Request، ويدويًا. ينفذ:

1. `python3 tools/validate_project.py`
2. `lua5.4 tests/run_tests.lua`
3. فحص Syntax لملفات Lua والسكربتات.
4. تجميع موارد المشروع بـ Bob لهدف Linux Headless.

نجاح هذا الـ Workflow يعني أن مراجع الموارد والسكربتات والشبكات مقبولة من Bob.

### APK تجريبي

Workflow **Build Android APK** يعمل عند Pull Request إلى `main` أو `master`، وعند الدفع إلى هذين الفرعين، ويمكن تشغيله يدويًا من تبويب Actions. يضمن ذلك اختبار حزمة Android قبل الدمج.
ينتج APK بمعماريتي `armv7-android` و`arm64-android`، موقّعًا بمفتاح Debug الذي يولّده Defold عند عدم تقديم Keystore.
حمّل الـ Artifact الذي يبدأ اسمه بـ `CoinRunner3D-android-debug-apk-` من صفحة التشغيل؛ ينتهي الاسم برقم Commit ويُحذف بعد 14 يومًا.

هذا الـ APK مناسب للتجربة على جهازك، وليس للنشر في Google Play.

### AAB موقّع للنشر

قبل تشغيل **Release Android AAB** أضف الأسرار التالية في
`Settings > Secrets and variables > Actions`:

| السر | القيمة |
| --- | --- |
| `ANDROID_KEYSTORE_BASE64` | محتوى ملف Keystore مرمّزًا بـ Base64 |
| `ANDROID_KEYSTORE_PASSWORD` | كلمة مرور Keystore والمفتاح |
| `ANDROID_KEY_ALIAS` | اسم Alias داخل Keystore |

إنشاء Keystore جديد عند الحاجة:

```bash
keytool -genkeypair -v \
  -keystore release.keystore \
  -alias coinrunner3d \
  -keyalg RSA -keysize 2048 -validity 10000
base64 -w 0 release.keystore > release.keystore.base64
```

احفظ `release.keystore` وكلمة المرور في مكان آمن خارج المستودع.
لا ترفع Keystore أو كلمة المرور إلى Git. ملف `.gitignore` يغطي `*.keystore` و`*.keystore.base64` وملف كلمة المرور. يجب أن تكون كلمة مرور المفتاح هي نفسها كلمة مرور Keystore في هذا المسار.

Workflow الإصدار يعمل يدويًا من `main` أو `master` أو وسم `v*` فقط، ويكتب مواد التوقيع بصلاحيات `600` ثم يحذفها دائمًا حتى عند الفشل. يُحذف Artifact الـ AAB بعد 30 يومًا. إجراءات GitHub الخارجية مثبتة ببصمات commit كاملة؛ Dependabot يراجع التحديثات أسبوعيًا.

الإصدار الحالي `1.2.2`، ورقم Android الحالي `version_code = 5`. قبل كل إصدار متجر لاحق، ارفع:

- `version` في قسم `[project]` داخل `game.project`.
- `version_code` في قسم `[android]`.
- `bundle_version` عند بناء iOS أو macOS.

## الرفع الآمن من Termux

يشغّل `bash tools/publish_github.sh` مدقق Python قبل تجهيز الملفات، ثم يشغّل اختبارات Lua 5.4 إن كان المفسّر متاحًا، ويفحص whitespace قبل إنشاء commit. إذا لم يكن Lua مثبتًا على الهاتف، لا يدّعي نجاح الاختبارات المحلية؛ يظهر تحذير ويظل نجاح Workflow **Validate** شرطًا قبل الدمج.
يرفض السكربت عنوان `origin` غير المتوقع، ويرفض تاريخ `main` البعيد غير المتوافق، ولا يستخدم force-push. إذا لم تكن هوية Git متاحة، يستخرج اسم المستخدم ومعرّف الحساب من `gh` بعد `git init` ويضبطهما بإعداد `--local` داخل هذا المستودع فقط؛ لا يغيّر إعداد Git العام. يجب أن يكون `gh auth status` ناجحًا قبل التنفيذ.

## البناء المحلي بـ Bob

```bash
curl --fail --location --output bob.jar \
  https://github.com/defold/defold/releases/download/1.14.2/bob.jar

# تجميع الموارد فقط
java --enable-native-access=ALL-UNNAMED -jar bob.jar --platform x86_64-linux --variant headless distclean build

# APK تجريبي
java --enable-native-access=ALL-UNNAMED -jar bob.jar \
  --platform armv7-android \
  --architectures armv7-android,arm64-android \
  --variant debug \
  --bundle-format apk \
  --bundle-output build/android \
  resolve distclean build bundle
```

## استكشاف الأخطاء

- **Bob لا يعمل**: تأكد أن `java -version` يعرض Java 25.
- **الـ Artifact غير موجود**: افتح سجل خطوة Bundle؛ الـ Workflow مضبوط ليفشل إذا لم ينتج APK أو AAB.
- **رفض تثبيت APK فوق نسخة سابقة**: النسخ التجريبية الموقعة بمفاتيح Debug مختلفة لا تُثبّت فوق بعضها؛ احذف النسخة القديمة أولًا.
- **تغيير أعداد العملات أو العوائق أو البيئة**: عدّل `main/config.lua` فقط، ثم شغّل `python3 tools/generate_collection.py` والمدقق؛ المولّد يقرأ الأعداد والمسافات من الإعدادات.

## دورة حياة الإصدار

1. عدّل الكود أو الأصول.
2. شغّل `python3 tools/validate_project.py` و`lua tests/run_tests.lua`.
3. ادفع إلى GitHub وراقب Workflow **Validate** حتى ينجح Bob Headless.
4. حمّل APK من **Build Android APK** واختبره على جهاز Android حقيقي: بدء، سحب، قفز، انزلاق، إيقاف، زر رجوع، إغلاق/فتح التطبيق، وحفظ أفضل نتيجة.
5. قبل إصدار المتجر ارفع `version` و`version_code` و`bundle_version` في iOS/macOS، حدّث `CHANGELOG.md`، ثم شغّل **Release Android AAB** يدويًا من فرع الإصدار أو وسم `v*`.
6. لا تغيّر Keystore بعد أول نشر؛ فقدانه يمنع تحديث التطبيق نفسه في Google Play.

## إعادة توليد الأصول

```bash
python3 -m pip install -r tools/requirements-assets.txt
python3 tools/generate_assets.py
python3 tools/generate_collection.py
python3 tools/validate_project.py
```

لا تغيّر إصدار Pillow بلا إعادة توليد الأصول ومراجعة الفرق؛ اختلاف إصدار مكتبة الصور قد يغيّر bytes الصور حتى لو بدا الرسم متطابقًا.

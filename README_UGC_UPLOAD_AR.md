# 🛍️ حزمة سكنات وإكسسوارات روبلوكس UGC الجاهزة للبيع (منفصلة أو حزم كاملة)

تم إنشاء وتصدير جميع الملفات عبر **Blender 5.3.1** بمواصفات متجر روبلوكس (**خامة واحدة موحدة `1024×1024` لكل مجسم + أقل من `4,000` مثلث لكل إكسسوار منفصل + R15 Rig كامل للحزم**).

---

## 📁 هيكل المجلدات الجاهزة للرفع
- `textures/UGC_Palette_1024.png` — ملف الألوان الموحد (`1024×1024`) المستخدم لكل السكنات والإكسسوارات.
- `exports/separate_accessories/` — **10 ملفات `.fbx` منفصلة** جاهزة للبيع كل قطعة لوحدها:
  1. `UGC_Teto_TwinDrills_Hair.fbx` (شعر تيتو الدريل — 4,000 مثلث)
  2. `UGC_Teto_FrenchBaguette.fbx` (باجيت تيتو — 1,028 مثلث)
  3. `UGC_Teto_ItaBackpack.fbx` (شنطة تيتو — 1,140 مثلث)
  4. `UGC_Miku_TwinTails_Hair.fbx` (شعر ميكو مع السماعات — 3,324 مثلث)
  5. `UGC_Miku_GreenOnion_Leek.fbx` (البصل الأخضر لميكو — 1,140 مثلث)
  6. `UGC_Miku_ItaBackpack.fbx` (شنطة ميكو — 1,140 مثلث)
  7. `UGC_SakuraMiku_TwinTails_Hair.fbx` (شعر الساكورا مع دبابيس الزهور — 3,296 مثلث)
  8. `UGC_SakuraMiku_PlushBag.fbx` (شنطة الساكورا — 1,140 مثلث)
  9. `UGC_SnowMiku_TwinTails_Hair.fbx` (شعر ميكو الثلجية مع بلورات الثلج — 2,888 مثلث)
  10. `UGC_SnowMiku_ScarfAndBow.fbx` (وشاح الشتاء + فيونكة الظهر — 1,104 مثلث)
- `exports/full_bundles/` — **8 ملفات `.fbx` للحزم الكاملة (R15 Rigged)**:
  - `Bundle_<Name>_BodyOnly_R15.fbx` — جسم الشخصية المربوط بـ 15 عظمة R15 (`Head_Geo`, `UpperTorso_Geo`, إلخ).
  - `Bundle_<Name>_CompletePack.fbx` — السكن الكامل مع الشعر وكل إكسسواراته في حزمة واحدة.

---

## 💰 كيف تبيع الإكسسوارات **منفصلة** في متجر روبلوكس (UGC Accessories)
1. افتح **Roblox Studio** ← من تبويب **Avatar** افتح **3D Importer** (`Import 3D`).
2. اختر أي ملف من `exports/separate_accessories/` (مثلاً `UGC_Teto_FrenchBaguette.fbx`).
3. تأكد أن خامة `textures/UGC_Palette_1024.png` مرفقة (مدمجة تلقائياً داخل الـ FBX ومتوفرة كملف منفصل أيضاً).
4. افتح **Accessory Fitting Tool (AFT)** في تبويب **Avatar**:
   - اختر المجسم ← حدد نوع الإكسسوار (`Hair` للشعر، `Back` للشنط والفيونكة، `Shoulder` أو `Back` أو `Waist` للباجيت والبصل الأخضر، `Neck` للوشاح).
   - اضبط المكان والحجم على المانيكان ← اضغط **Generate MeshPart Accessory**.
5. كليك يمين على الـ `Accessory` في الـ Explorer ← **Save to Roblox...** ← اختر **Avatar Item** وحدد السعر بالروبوكس وانشره للبيع في المتجر (يظهر مباشرة في كل مابات السكنات مثل **Catalog Avatar Creator**!).

---

## 📦 كيف تبيع السكن كـ **حزمة كاملة (Avatar Character Bundle)**
1. في **Roblox Studio** ← **Import 3D** ← استورد `Bundle_<Name>_BodyOnly_R15.fbx` (أو `CompletePack.fbx`).
2. لرفع حزمة شخصية رسمية في **Creator Hub** تحتاج إضافة قفص الملابس (`_OuterCage` / `_InnerCage` ونقاط `Attachment` القياسية من قالب روبلوكس الرسمي لـ Blender) إذا كنت ترفعها كـ **Avatar Body Bundle** يدعم الملابس الطبقية (Layered Clothing).
3. **الحل الأسرع والأكثر ربحاً في UGC**: ارفع قطع الطقم منفصلة (الشعر + الشنطة + الباجيت/البصل + الملابس) حتى يقدر اللاعب يشتري قطعة واحدة **أو** يشتري الطقم كامل مع بعض داخل **Catalog Avatar Creator**!

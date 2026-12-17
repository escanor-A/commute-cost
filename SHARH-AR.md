# شرح بالعامية المصرية

## المشكلة ببساطة

محدش بيحسب المشوار باللتر، الناس بتحسبه بـ "أفول مرتين في الأسبوع". والنتيجة إن الرقم الحقيقي مخفي: المشوار بيكلفك كام في الشهر، ولو حد شارك معاك العربية بتوفر كام فعلاً.

مع بنزين 92 بـ 24.50 جنيه للتر، مشوار 100 كيلو رايح جاي في اليوم بيبقى رقم كبير، بس إنت مش حاسسه لأنه بيتدفع شوية شوية على المحطة.

البرنامج ده بيحوّل المسافة لفلوس: المشوار الواحد، والرايح جاي، والشهر، ونصيب كل واحد لو العربية مشتركة.

## من فين الأرقام

**أسعار البنزين**: في ملف `prices.json`، وهي الأسعار الرسمية من لجنة التسعير التلقائي، سارية من **10 ديسمبر 2026**:

| الوقود | جنيه/لتر |
|---|---|
| بنزين 95 | 26.50 |
| بنزين 92 | 24.50 |
| بنزين 80 | 22.75 |
| سولار | 22.50 |

المصادر مكتوبة في الملف نفسه (اليوم السابع 10 ديسمبر، مصراوي، تليجراف مصر 16 ديسمبر). اللجنة بتجتمع كل 3 شهور، والاجتماع الجاي في آخر مارس 2027. لو الأسعار اتغيرت، بتعدّل الملف بس، والكود ما بيتلمسش.

**المسافة**: من OSRM، وهو routing مجاني على بيانات OpenStreetMap. لو إنت عارف المسافة، بتبعت `--km` وخلاص.

**الاستهلاك**: رقم عربيتك إنت (لتر لكل 100 كم). الافتراضي 7.5 رقم شائع لعربية صغيرة، **مش** قياس لعربيتك، فغيّره.

## الحسبة (قبل الكود)

```
لترات = المسافة ÷ 100 × الاستهلاك
التكلفة = اللترات × سعر اللتر
الشهر = التكلفة × 2 (رايح جاي) × عدد الأيام
نصيب الفرد = الشهر ÷ عدد الأشخاص
```

## `commute.py` سطر بسطر

### الاستيراد والثوابت

```python
import argparse, json, urllib.request
from pathlib import Path

PRICES_PATH = Path(__file__).with_name("prices.json")
OSRM = "https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false"
```

- `urllib.request` هي الـ HTTP client بتاعة الـ standard library، مفيش `requests`.
- `OSRM` فيه **placeholders**، ولاحظ إن الترتيب `lon,lat` مش `lat,lon`: OSRM بيطلب الطول الأول. ده أشهر غلطة في التكامل ده، وعلشان كده الدالة اللي تحت بتقلب الترتيب.
- `overview=false` معناها مش عايزين شكل الخط على الخريطة، عايزين المسافة بس، فالرد أصغر وأسرع.

### قراءة الأسعار

```python
def load_prices(path=PRICES_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
```

- الأسعار في ملف خارجي مش جوه الكود، علشان تحديثها ما يحتاجش لمس الكود، ولأن السعر له تاريخ (`effective_date`) لازم يفضل معروض.

### قراءة الإحداثيات

```python
def parse_point(text):
    parts = text.split(",")
    if len(parts) != 2:
        raise ValueError("expected 'lat,lon', got {!r}".format(text))
    try:
        lat, lon = float(parts[0]), float(parts[1])
    except ValueError:
        raise ValueError("latitude and longitude must be numbers, got {!r}".format(text))
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("coordinates out of range: {!r}".format(text))
    return lat, lon
```

- الدالة دي كلها **validation**: بنقسم النص، نتأكد إن فيه جزءين، نحولهم لأرقام، ونتأكد إنهم في المدى الصح.
- `try/except` حوالين التحويل علشان لو المستخدم كتب اسم مدينة بدل أرقام، الرسالة تبقى مفهومة.
- فحص المدى مهم: `lat` من -90 لـ 90 و`lon` من -180 لـ 180. رقم زي 129 كان هيروح للـ API ويرجع خطأ غامض.

### جلب المسافة

```python
def route(origin, destination, timeout=30):
    url = OSRM.format(lon1=origin[1], lat1=origin[0], lon2=destination[1], lat2=destination[0])
    request = urllib.request.Request(url, headers={"User-Agent": "commute-cost"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.load(response)
    if data.get("code") != "Ok" or not data.get("routes"):
        raise RuntimeError("no route found: {}".format(data.get("code")))
    best = data["routes"][0]
    return best["distance"] / 1000.0, best["duration"] / 60.0
```

- `origin[1], origin[0]` هي القلب: الـ tuple عندنا `(lat, lon)` والـ URL عايز `lon,lat`.
- فحص `code` قبل استخدام الرد: الـ API بيرجّع `"Ok"` لو لقى طريق، وأي حاجة تانية معناها مفيش نتيجة، وبنوقف برسالة بدل ما نكمل بأرقام فاضية.
- `distance` بترجع **بالمتر** و`duration` **بالثواني**، فبنقسم على 1000 و60 علشان نطلع كيلومتر ودقيقة.

### الحسبة

```python
def litres_for(km, litres_per_100km):
    if km < 0 or litres_per_100km <= 0:
        raise ValueError("distance cannot be negative and consumption must be positive")
    return km / 100.0 * litres_per_100km


def cost_for(km, litres_per_100km, price_per_litre):
    return litres_for(km, litres_per_100km) * price_per_litre
```

- دالتين صغيرين بدل دالة كبيرة: `litres_for` بتحسب اللترات، و`cost_for` بتبني عليها. كل واحدة ليها **test** لوحدها.
- الشروط في الأول: مسافة سالبة أو استهلاك صفر مالهمش معنى، والأفضل نوقف بدل ما نطلّع رقم غلط.

### الـ CLI والطباعة

```python
parser.add_argument("--fuel", default="92", help="95, 92, 80 or diesel (default: 92)")
parser.add_argument("--consumption", type=float, default=7.5, metavar="L/100KM", ...)
parser.add_argument("--days", type=int, default=22, ...)
parser.add_argument("--people", type=int, default=1, ...)
```

- كل الأرقام اللي بتتغير من واحد للتاني بقت **options** بقيم افتراضية معقولة، فالأمر بيشتغل من غير أي flag.
- لو المستخدم كتب وقود مش موجود في الملف، البرنامج بيقوله الاختيارات المتاحة بدل ما يقع بـ `KeyError`.
- `result` dict واحد بيتطبع إما JSON أو جدول، فالحسبة مكتوبة مرة واحدة.

## الـ tests

`test_commute.py` بيختبر من غير إنترنت:

- اللترات: 100 كم باستهلاك 7.5 = 7.5 لتر، ونص المسافة بنص اللترات، وصفر مسافة = صفر.
- المدخلات الغلط: مسافة سالبة واستهلاك صفر لازم يرفعوا `ValueError`.
- التكلفة: 100 كم × 7.5 لتر × 24.50 = 183.75 جنيه، وده اختبار على رقم محسوب بالإيد.
- **جدول الأسعار نفسه**: الاختبار بيتأكد إن 92 = 24.50 و95 = 26.50 و80 = 22.75 والسولار = 22.50. ده مهم لأن الأرقام دي هي اللي بتتغير كل 3 شهور، والاختبار بيمسك أي تعديل غلط في الملف.
- الإحداثيات: الزوج الصح، رقم واحد، حروف، ورقم بره المدى.

## الفقرة اللي تقولها بصوت عالي

> محدش بيحسب المشوار باللتر، الناس بتحسبه بـ "أفول مرتين في الأسبوع"، فالرقم الحقيقي مخفي. البرنامج ده بياخد المسافة من OSRM على بيانات OpenStreetMap، وسعر اللتر الرسمي من ملف فيه تاريخ القرار والمصدر، ويطلعلك تكلفة المشوار الواحد والرايح جاي والشهر، ونصيب كل واحد لو العربية مشتركة. الحسبة بسيطة: المسافة ÷ 100 × استهلاك العربية = لترات، × سعر اللتر = فلوس. وفيه اختبارات بتتأكد من الحسبة ومن جدول الأسعار نفسه، والبرنامج بيقولك صريح إنه بيحسب البنزين بس مش التوكيل ولا الإطارات.

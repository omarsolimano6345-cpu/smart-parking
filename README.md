# Smart Parking — CS313 Artificial Intelligence

مشروع جراج ذكي من دورين، بيطبق سكاشن المادة من 1 لـ 7.

## التشغيل
محتاج Python 3.9 أو أحدث، من غير أي تثبيت:

    python server.py              # افتح http://localhost:8000
    python -m unittest -v         # الاختبارات

## الربط بالسلايدات
| الملف | السكشن | المحتوى |
|---|---|---|
| `parking/problem.py` | S3, S4, S5 | كلاس `Problem` وخريطة السلايدات |
| `parking/garage.py` | S3, S5 | الأجزاء الخمسة، التكاليف، الـ heuristic |
| `parking/abstraction.py` | S3 | صياغة الـ decision points |
| `parking/search.py` | S4, S5 | BFS, DFS, IDS/DLS, UCS, Greedy, A* |
| `parking/agents.py` | S1, S2 | PEAS، الـ agents الخمسة، مقياس الأداء |
| `parking/adversarial.py` | S6 | Minimax, Alpha-Beta, EVAL |
| `parking/genetic.py` | S7 | roulette, crossover, mutation, elitism |
| `server.py`, `web/` | S1 | الواجهة |

## إضافات
- **Slides lab:** جداول S5 وتتبع alpha-beta ومثال الـ GA بنفس أرقام السلايدات (parking/lab.py).
- **Race:** BFS وUCS وA* جنب بعض.
- **Live traffic** (`parking/traffic.py`): عربيات كتير داخلة وخارجة (S2 multi-agent).
- **Auto demo:** زرار بيلف على كل التابات لوحده.

## سيناريو العرض (5 دقايق)
1. **Search:** دوس على BFS ثم A* وقارن المربعات الزرقا وعدد الـ taken out. زوّد زحمة وشغّل تاني.
2. **Best spot:** العربية ماشية، اقفل طريق أو احجز الركنة: هيعيد التخطيط من مكانه. غيّر نوع السواق.
3. **Agents:** نفس الـ 500 عالم لكل agent.
4. **Duel:** سواقين بيتنافسوا، وقارن عدد الـ leaves.
5. **Genetic:** توزيع 12 عربية مع بعض، مقارنة بـ "اللي ييجي الأول".

## أمثلة اختبار من السلايدات
| المثال | المتوقع |
|---|---|
| S5 الخريطة: UCS / Greedy / A* | 5 km (7 nodes) / 10 km (3) / 5 km (4) |
| S6 شجرة السلايدات | القيمة 3 |
| S6 Alpha-beta | القيمة 5 بـ 5 من 8 leaves، والتمرين 6 من 9 |
| S7 roulette / cut 2 / bit flip | X2, X4, X1, X2 / 1000, 1101 / 1010 |

## أسئلة ممكن تتسألها
- **ليه A* optimal هنا؟** الـ h هي Manhattan + 5 لكل دور، بتتجاهل الحيطان والزحمة، فعمرها ما تزيد عن التكلفة الحقيقية.
- **ليه Goal-based ساعات أحسن من Utility-based؟** في الجراج الزحمة جداً، الركنة الأقرب للأسانسير ممكن تتاخد قبل ما توصل. الـ utility من غير تقدير للمخاطرة بيجري ورا ركن بعيدة. الـ Learning بيحسن ده شوية بس. في جراج أقل زحمة (70%) الـ Utility أحسن.
- **الـ Learning بيتعلم إيه؟** معدل خطف كل ركنة من 500 عالم تدريب منفصلين عن عوالم الاختبار. التحسن صغير.
- **الـ GA أحسن بكتير؟** مش دايماً. المسألة صغيرة والـ baseline قوي، فالفرق ممكن يكون بسيط، ومفيش ضمان إنه optimal (S7).

## تبسيطات وافتراضات
- محاكاة فقط، من غير hardware.
- تكلفة الـ ramp = 5، ووزن المشي = 2، والفشل = 200: اختيارات مننا.
- IDS/DLS بيتخطوا state اتزارت بعمق أقل أو مساوي (إضافة على السلايدات عشان السرعة).
- الركن مش zero-sum بالكامل، والـ Duel تبسيط.

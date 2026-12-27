from pathlib import Path
import json,hashlib
from gevp import run
root=Path(__file__).resolve().parent.parent
rows=json.loads((root/'runs/gevp.json').read_text())
out=['AXIOM | التقرير الختامي لدراسة SU(2) المحدودة','الحكم غير حاسم. لم يظهر زوج كتل متجاورة مستوفٍ لشروط الثبات في أي من القنوات الثلاث. هذا لا ينفي وجود فجوة كتلة.','الاقتران 2.3 في جميع التجارب. لا توجد معايرة للحجم الفيزيائي أو دراسة لحد الاستمرار.','الحجم | البداية | البذرة | العينات | الفاصل بالمسحات | عدد تحليلات القنوات ذات زوج مرشح']
for r in sorted(rows,key=lambda a:a['parameters']['seed']):
    p=r['parameters']
    check=run(r['replay']['arguments']['query'])
    if check!=r:raise ValueError('report mismatch')
    count=sum(bool(v['pairs']) for c in r['channels'].values() for v in c['trials'].values())
    out.append(f"{p['space']}³×{p['time']} | {'عشوائية' if p['hot'] else 'وحدة'} | {p['seed']} | {p['samples']} | {p['stride']} | {count}")
out.extend(['يشمل التحليل مؤثرين وقنوات A1++ وE++ وT2++ ومرجعين زمنيين وثلاث تقسيمات للعينات. هذه فحوص مترابطة وليست تجارب مستقلة. الزمن 8 لا يتيح اختبار زوج كامل عند المرجع 1.','استعاد الاختبار المصطنع كتلة 0.63 بعد تغيير الأساس. هذه قيمة اختبار فقط.','لا نبلغ عن نسب الكتل أو الانقسام أو فجوة فيزيائية. المطلوب لاحقاً إشارات أوضح عند أزمنة متباعدة، وأحجام أكبر ومعايرة المقياس عند عدة اقترانات.'])
print('\n'.join(out))

"""Finite evidence only. Inputs are JSON data, never executable code."""
import ast
from fractions import Fraction
import json
import math
import sys
import poly


def evaluate(node, point):
    # Only called after the bounded polynomial grammar has accepted the input.
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return point[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -evaluate(node.operand, point)
    if not isinstance(node, ast.BinOp):
        raise ValueError
    a, b = evaluate(node.left, point), evaluate(node.right, point)
    if isinstance(node.op, ast.Add):
        v = a + b
    elif isinstance(node.op, ast.Sub):
        v = a - b
    elif isinstance(node.op, ast.Mult):
        v = a * b
    elif isinstance(node.op, ast.Pow) and 0 <= b <= 32:
        v = a ** b
    else:
        raise ValueError
    if v.bit_length() > 8192:
        raise OverflowError
    return v


def claim(q):
    try:
        row = poly.solve(q)
    except (ValueError, SyntaxError, RecursionError):
        return dict(status="UNSUPPORTED", reason="صيغة غير مدعومة أو تجاوز حدود التوسعة")
    if row["status"] == "REFUTED":
        try:
            a,b = [evaluate(ast.parse(side.strip().replace("^","**"),mode="eval").body,
                            row["counterexample"]) for side in row["formal"].split("=")]
            if a == b or a-b != row["difference"]:
                raise ValueError
            row.update(left=str(a), right=str(b), difference=str(a-b), substitution_checked=True)
        except (ValueError, OverflowError, RecursionError, KeyError):
            return dict(status="INCONCLUSIVE", reason="تعذّر تأكيد المثال المضاد بالتعويض")
    return row


def audit_identities(identities):
    if not 1 <= len(identities) <= 24 or any(len(q.encode())>256 for q in identities):
        raise ValueError
    rows = [dict(index=i, input=q, **claim(q)) for i,q in enumerate(identities,1)]
    counts = {s:sum(r["status"]==s for r in rows)
              for s in ["PROVED","REFUTED","UNSUPPORTED","INCONCLUSIVE"]}
    status = ("REFUTED" if counts["REFUTED"] else
              "PROVED" if counts["PROVED"]==len(rows) else "INCONCLUSIVE")
    return dict(status=status, counts=counts, rows=rows, lean=False,
                summary_ar="الحكم على اجتماع المساويات المدخلة فقط بالتوسعة الصحيحة. لا يشمل بقية الورقة أو صحة نقل المعادلات.",
                next_ar="راجع طرفي كل مساواة مرفوضة عند القيم المعروضة وافحص الصيغ غير المدعومة يدوياً.")


def num(x):
    if type(x) not in (int,float) or not math.isfinite(x):
        raise ValueError
    return Fraction(str(x))


def analyze_convergence(steps,values,tolerance,errors=None,target=None):
    n=len(steps)
    if not 4<=n<=128 or len(values)!=n or errors is not None and len(errors)!=n:
        raise ValueError
    h,y,e=([num(v) for v in a] for a in (steps,values,errors if errors is not None else [0]*n))
    tol=num(tolerance)
    if min(h)<=0 or any(a<=b for a,b in zip(h,h[1:])) or min(e)<0 or tol<=0:
        raise ValueError
    delta=[b-a for a,b in zip(y,y[1:])]
    radii=[a+b for a,b in zip(e,e[1:])]
    low=[max(0,abs(d)-r) for d,r in zip(delta,radii)]
    high=[abs(d)+r for d,r in zip(delta,radii)]
    # The last four observations must agree pairwise, even at opposite error bounds.
    width=max(abs(y[i]-y[j])+e[i]+e[j] for i in range(n-4,n) for j in range(i+1,n))
    flips=sum(a*b<0 for a,b in zip(delta[-3:],delta[-2:]))
    contracting=high[-1]<low[-2] and high[-2]<low[-3]
    trend=("FLAT" if not any(high[-3:]) else "OSCILLATING" if flips else
           "CONTRACTING" if contracting else "GROWING" if low[-1]>high[-2] and low[-2]>high[-3]
           else "UNRESOLVED")
    target_test="NOT_REQUESTED"
    if target is not None:
        gap=abs(y[-1]-num(target))
        target_test=("WITHIN" if gap+e[-1]<=tol else "OUTSIDE" if gap-e[-1]>tol else "UNCERTAIN")
    stable=width<=tol
    order=estimate=None
    ratios=[a/b for a,b in zip(h,h[1:])]
    if (contracting and not flips and low[-1]>0 and
        max(ratios[-3:])/min(ratios[-3:])<=Fraction(1000001,1000000)):
        r=ratios[-1]
        if float(r)>1:
            orders=[math.log(float(abs(a/b)))/math.log(float(r))
                    for a,b in zip(delta[-3:],delta[-2:])]
            if min(orders)>0 and max(orders)<=1.2*min(orders):
                order=orders[-1]
                estimate=float(y[-1]+delta[-1]/(abs(delta[-2]/delta[-1])-1))
    return dict(status="OBSERVED" if stable else "INCONCLUSIVE", trend=trend,
                stable_last_four=stable, max_pair_gap=float(width), target_at_finest=target_test,
                errors_supplied=errors is not None, observed_order=order, richardson_estimate=estimate,
                summary_ar=("آخر أربع قيم متوافقة ضمن السماحية." if stable else "لم يثبت استقرار آخر أربع قيم ضمن السماحية.")
                +" المقارنة بالهدف تخص آخر قيمة فقط. لا يثبت الفحص وجود نهاية أو صحة النموذج.",
                next_ar="أضف خطوة أصغر مستقلة وافحص أثر الحجم وثبّت الوحدات. تقدير ريتشاردسون مشروط بافتراض أن الخطأ يتناسب مع قوة ثابتة من حجم الخطوة.")


def run(tool, args):
    try:
        result={"audit_identities":audit_identities,"analyze_convergence":analyze_convergence}[tool](**args)
        result["replay"]={"tool":tool,"arguments":args,"schema":"axiom.lab.v1"}
        return json.dumps(result,ensure_ascii=False,allow_nan=False)
    except (ValueError, ArithmeticError, TypeError, KeyError):
        return json.dumps(dict(status="INVALID_RUN",reason="تحقق من القيم والأطوال وترتيب الخطوات ونطاق الأعداد"),ensure_ascii=False)


if __name__=="__main__":
    print(run(sys.argv[1], json.loads(sys.argv[2])))

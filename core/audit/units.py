"""Dimension-only grammar; never evaluate user-supplied Python."""
import ast,json,math,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'extensions/python'))
from importlib.metadata import version
try:
    from ucon import parse,constants
    if version('ucon')!='2.4.4':
        raise ImportError('unsupported ucon')
except ImportError:
    if __name__!='__main__': raise
    print(json.dumps(dict(status='INVALID_RUN',reason='UCON_MISSING_OR_INCOMPATIBLE',
                          required='ucon==2.4.4',retry_automatically=False)))
    sys.exit(0)


class Mismatch(Exception):
    pass


def unit(s):
    if not isinstance(s,str) or not s.strip() or len(s)>96 or re.search(r'\d{4,}',s):
        raise ValueError
    return parse('1 '+s.strip()).unit


def dimension(node,env):
    if isinstance(node,ast.Name):
        return env[node.id]
    if isinstance(node,ast.Constant) and type(node.value) in (int,float):
        return unit('1').dimension
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
        return dimension(node.operand,env)
    if not isinstance(node,ast.BinOp):
        raise ValueError
    a=dimension(node.left,env)
    if isinstance(node.op,ast.Pow):
        n=ast.literal_eval(node.right)
        if type(n)!=int or abs(n)>12 or isinstance(node.left,ast.BinOp) and isinstance(node.left.op,ast.Pow):
            raise ValueError
        return a**n
    b=dimension(node.right,env)
    if isinstance(node.op,(ast.Add,ast.Sub)):
        if a!=b:
            raise Mismatch(str(a),str(b))
        return a
    if isinstance(node.op,ast.Mult):
        return a*b
    if isinstance(node.op,ast.Div):
        return a/b
    raise ValueError


def check_dimensions(equation,bindings):
    if len(equation)>256 or not 1<=len(bindings)<=24 or equation.count('=')!=1:
        raise ValueError
    env={k:unit(v).dimension for k,v in bindings.items()}
    left,right=[dimension(ast.parse(s.strip().replace('^','**'),mode='eval').body,env)
                for s in equation.split('=')]
    if left!=right:
        raise Mismatch(str(left),str(right))
    return dict(status='DIMENSIONALLY_CONSISTENT',dimension=str(left),
                summary_ar='الأبعاد متوافقة. لا يثبت الفحص صحة القانون أو قيم الثوابت أو اتجاه المتجهات.')


def quantity(op,a,b=None):
    if op=='constant' and b is None:
        c=constants.get_constant_by_symbol(a)
        if c is None:
            raise ValueError
        return dict(status='REFERENCE',symbol=c.symbol,value=c.value,unit=str(c.unit).split(" ",1)[-1].rstrip(">"),
                    uncertainty=c.uncertainty,source=c.source,category=c.category,display=str(c))
    x=parse(a)
    if op=='parse' and b is None:
        z=x
    elif op=='convert':
        target=unit(b)
        if x.unit.dimension!=target.dimension:
            raise Mismatch(str(x.unit.dimension),str(target.dimension))
        z=x.to(target)
    else:
        y=parse(b)
        if op in ('add','sub','compatible'):
            if x.unit.dimension!=y.unit.dimension:
                raise Mismatch(str(x.unit.dimension),str(y.unit.dimension))
            if op=='compatible':
                return dict(status='DIMENSIONALLY_CONSISTENT',dimension=str(x.unit.dimension))
        if op=='div' and y.quantity==0:
            return dict(status='INVALID_RUN',reason='ZERO_DIVISOR')
        z={'add':lambda:x+y,'sub':lambda:x-y,'div':lambda:x/y,'mul':lambda:x*y}[op]()
    if not math.isfinite(z.quantity):
        raise ValueError
    return dict(status='COMPUTED',value=z.quantity,unit=str(z.unit).split(" ",1)[-1].rstrip(">"),display=str(z),
                dimension=str(z.unit.dimension),uncertainty=z.uncertainty,
                summary_ar='عدم اليقين هنا خاص بالقياس والحساب العددي ولا يضمن احتواء القيمة الحقيقية.')


def run(tool,args):
    try:
        result={'quantity':quantity,'check_dimensions':check_dimensions}[tool](**args)
    except Mismatch as e:
        result=dict(status='DIMENSION_MISMATCH',left=e.args[0],right=e.args[1],
                    summary_ar='الأبعاد مختلفة. راجع الوحدات قبل الحساب.')
    except Exception as e:
        result=dict(status='INVALID_RUN',reason=type(e).__name__)
    result['scope']='اتساق الأبعاد شرط لازم ولا يكفي لصحة القانون. عدم يقين القياس ليس فاصلاً مضموناً.'
    result.update(engine='ucon',version='2.4.4',replay=dict(tool=tool,arguments=args,schema='axiom.lab.v1'))
    return result


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],json.loads(sys.argv[2])),ensure_ascii=False,allow_nan=False))

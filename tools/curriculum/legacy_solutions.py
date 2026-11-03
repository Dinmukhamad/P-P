"""Post-attempt references for the already published lessons; keys are immutable."""
import textwrap
SOL={}
def put(key,code): SOL[key]=textwrap.dedent(code).strip()+'\n'
put('w2d3t06','def average_middle(a):\n    return round((sum(a)-min(a)-max(a))/(len(a)-2),2)')
put('w2d3t07','def neither(a):\n    for x in a:\n        if min(a)<x<max(a): return x\n    return -1')
put('w2d3t08','''
def product_difference(nums):
    low1=low2=10001
    high1=high2=0
    for x in nums:
        if x<low1: low1,low2=x,low1
        elif x<low2: low2=x
        if x>high1: high1,high2=x,high1
        elif x>high2: high2=x
    return high1*high2-low1*low2
''')
put('w2d3t09','''
def third_max(nums):
    a=b=c=None
    for x in nums:
        if x==a or x==b or x==c: continue
        if a is None or x>a: a,b,c=x,a,b
        elif b is None or x>b: b,c=x,b
        elif c is None or x>c: c=x
    return a if c is None else c
''')
put('w2d4t02','def average(scores):\n    a=[x for x in scores if 0<=x<=100]\n    return round(sum(a)/len(a),1) if a else None')
put('w2d4t07','def above_average(a):\n    return sum(x>sum(a)/len(a) for x in a) if a else 0')
put('w2d5t02','def count_valid(scores):\n    return sum(0<=x<=100 for x in scores)')
put('w3d1t02','def digits_count(n):\n    count=1\n    while n>=10:\n        count+=1; n//=10\n    return count')
put('w3d4t02','def first_multiple(numbers,k):\n    for i,x in enumerate(numbers):\n        if x%k==0: return i\n    return -1')
put('w3d4t07','def two_sum(nums,target):\n    for i in range(len(nums)):\n        for j in range(i+1,len(nums)):\n            if nums[i]+nums[j]==target: return [i,j]\n    return [-1,-1]')
put('w3d5t02','def sum_valid(data):\n    i=0; total=0\n    while data[i]!=-1:\n        value=data[i]; i+=1\n        if not 0<=value<=100: continue\n        total+=value\n    return total')
put('w4d1t02','def mask(s):\n    return "*"*max(0,len(s)-4)+s[-4:]')
put('w4d2t02','def count_words(text):\n    count=0; inside=False\n    for c in text:\n        if c==" ": inside=False\n        elif not inside:\n            count+=1; inside=True\n    return count')
put('w4d3t02','def report_line(name,done,total):\n    return f"{name}: {done}/{total} ({done*100//total}%)" if total else f"{name}: нет задач"')
put('w4d4t02','def tidy_names(text):\n    return ", ".join(x.strip().capitalize() for x in text.split(",") if x.strip())')
put('w4d5t01','''
def check_id(s):
    if not 6<=len(s)<=12: return 'длина должна быть от 6 до 12'
    if not 'a'<=s[0]<='z': return 'первый символ должен быть латинской буквой'
    digit=False
    for c in s:
        if not ('a'<=c<='z' or '0'<=c<='9' or c=='_'): return f"недопустимый символ '{c}'"
        if '0'<=c<='9': digit=True
    return 'ok' if digit else 'нужна хотя бы одна цифра'
''')
put('w4d5t02','def clean_title(title):\n    return title.strip().capitalize()')
put('w5d1t02','def positions(items,value):\n    return [i for i,x in enumerate(items) if x==value]')
put('w5d1t06','def smaller_counts(nums):\n    return [sum(y<x for y in nums) for x in nums]')
put('w5d1t07','def shuffle(nums):\n    n=len(nums)//2; result=[]\n    for i in range(n): result.extend([nums[i],nums[i+n]])\n    return result')
put('w5d1t08','def good_pairs(nums):\n    return sum(nums[i]==nums[j] for i in range(len(nums)) for j in range(i+1,len(nums)))')
put('w5d2t02','def rotate(items,k):\n    if not items: return []\n    k%=len(items)\n    return items[k:]+items[:k]')
put('w5d2t03','def remove_all(nums,val):\n    return [x for x in nums if x!=val]')
put('w5d2t04','def move_zeroes(nums):\n    a=[x for x in nums if x!=0]\n    return a+[0]*(len(nums)-len(a))')
put('w5d2t05','def insert_position(nums,target):\n    return sum(x<target for x in nums)')
put('w5d2t06','def reverse_in_place(chars):\n    lo=0; hi=len(chars)-1\n    while lo<hi:\n        chars[lo],chars[hi]=chars[hi],chars[lo]; lo+=1; hi-=1\n    return chars')
put('w5d2t07','def merge_sorted(a,b):\n    i=j=0; result=[]\n    while i<len(a) and j<len(b):\n        if a[i]<=b[j]: result.append(a[i]); i+=1\n        else: result.append(b[j]); j+=1\n    return result+a[i:]+b[j:]')
put('w5d2t08','def unique_sorted(nums):\n    result=[]\n    for x in nums:\n        if not result or x!=result[-1]: result.append(x)\n    return result')
put('w5d3t01','def at_least(scores,limit):\n    return [x for x in scores if x>=limit]')
put('w5d3t02','def find_name(names,query):\n    for i,name in enumerate(names):\n        if name.strip().lower()==query.strip().lower(): return i\n    return -1')
put('w5d3t06','def argmax(nums):\n    best=0\n    for i in range(1,len(nums)):\n        if nums[i]>nums[best]: best=i\n    return best')
put('w5d3t07','def majority(nums):\n    candidate=None; count=0\n    for x in nums:\n        if not count: candidate=x\n        count+=1 if x==candidate else -1\n    return candidate')
put('w5d3t08','def intersection(a,b):\n    result=[]\n    for x in a:\n        if x in b and x not in result: result.append(x)\n    return result')
put('w5d4t04','def by_length(words):\n    return sorted(words,key=lambda w:(len(w),w))')
put('w5d4t05','def even_first(nums):\n    return [x for x in nums if x%2==0]+[x for x in nums if x%2!=0]')
put('w5d4t06','def by_height(names,heights):\n    return [names[i] for i in sorted(range(len(names)),key=lambda i:-heights[i])]')
put('w5d4t07','def largest_perimeter(sides):\n    a=sorted(sides)\n    for i in range(len(a)-1,1,-1):\n        if a[i-2]+a[i-1]>a[i]: return sum(a[i-2:i+1])\n    return 0')
put('w5d4t08','def closest_pairs(nums):\n    a=sorted(nums); diff=min(b-a for a,b in zip(a,a[1:]))\n    return [[a,b] for a,b in zip(a,a[1:]) if b-a==diff]')
put('w5d5t01','def report(scores,limit):\n    a=[x for x in scores if 0<=x<=100]\n    return len(a),max(a) if a else None,min(a) if a else None,[x for x in a if x<limit],[x for x in scores if not 0<=x<=100]')
put('w5d5t02','def drop_invalid(scores):\n    return [x for x in scores if 0<=x<=100]')
put('w5d5t03','def count_negatives(grid):\n    return sum(x<0 for row in grid for x in row)')
put('w5d5t04','def good_triplets(arr,a,b,c):\n    return sum(abs(arr[i]-arr[j])<=a and abs(arr[j]-arr[k])<=b and abs(arr[i]-arr[k])<=c for i in range(len(arr)) for j in range(i+1,len(arr)) for k in range(j+1,len(arr)))')
put('w5d5t05','def summary_ranges(nums):\n    result=[]; i=0\n    while i<len(nums):\n        start=nums[i]\n        while i+1<len(nums) and nums[i+1]==nums[i]+1: i+=1\n        end=nums[i]; result.append(str(start) if start==end else f"{start}->{end}"); i+=1\n    return result')
put('w6d1t01','def reward(hours,quality):\n    if hours<0 or not 0<=quality<=100: return "ошибка ввода"\n    if quality>=95 and hours>=160: return "премия"\n    return "бонус" if quality>=90 else "нет награды"')
put('w6d1t08','def gcd(a,b):\n    while b: a,b=b,a%b\n    return a\ndef gcd_list(nums):\n    return gcd(min(nums),max(nums))')
put('w6d1t09','''
def to_words(num):
    small=['','One','Two','Three','Four','Five','Six','Seven','Eight','Nine','Ten','Eleven','Twelve','Thirteen','Fourteen','Fifteen','Sixteen','Seventeen','Eighteen','Nineteen']
    tens=['','','Twenty','Thirty','Forty','Fifty','Sixty','Seventy','Eighty','Ninety']
    def chunk(n):
        result=[]
        if n>=100: result += [small[n//100],'Hundred']; n%=100
        if n>=20: result.append(tens[n//10]); n%=10
        if n: result.append(small[n])
        return ' '.join(result)
    if num==0: return 'Zero'
    result=[]
    for value,label in [(10**9,'Billion'),(10**6,'Million'),(1000,'Thousand'),(1,'')]:
        part,num=divmod(num,value)
        if part: result.append((chunk(part)+' '+label).strip())
    return ' '.join(result)
''')
put('w6d1tp','def validate_score(score):\n    return type(score) is int and 0<=score<=100')
put('w6d2t01','def is_bonus(quality,limit=90):\n    return quality>=limit')
put('w6d2t02','def count_above(values,limit):\n    return sum(x>limit for x in values)')
put('w6d2t03','def format_name(first,last,upper=False):\n    result=f"{last} {first}"\n    return result.upper() if upper else result')
put('w6d2t04','def clamp(x,low=0,high=100):\n    return min(high,max(low,x))')
put('w6d2t05','def repeat_word(word,times=2,sep=" "):\n    return sep.join([word]*times)')
put('w6d2t06','def add_item(item,items=None):\n    if items is None: items=[]\n    items.append(item)\n    return items\ndef check():\n    return [add_item(1),add_item(2),add_item(3,[10])]')
put('w6d2t07','def make_counter():\n    count=0\n    def counter():\n        nonlocal count\n        count+=1\n        return count\n    return counter\ndef run(n):\n    a=make_counter(); b=make_counter()\n    return [[a() for _ in range(n)],b()]')
put('w6d2t08','def apply(op,x):\n    if op=="inc": return x+1\n    if op=="double": return x*2\n    if op=="square": return x*x\n    if op=="neg": return -x\n    raise ValueError(op)\ndef apply_ops(ops,x):\n    for op in ops: x=apply(op,x)\n    return x')
put('w6d2t09','''
def calculate(s):
    stack=[]; number=0; sign='+'
    for char in s+'+':
        if char.isdigit(): number=number*10+int(char)
        if char in '+-*/':
            if sign=='+': stack.append(number)
            elif sign=='-': stack.append(-number)
            elif sign=='*': stack.append(stack.pop()*number)
            else:
                value=stack.pop()
                stack.append((1 if value>=0 else -1)*(abs(value)//number))
            sign=char; number=0
    return sum(stack)
''')
put('w6d3t01','def parse_scores(text):\n    return [int(x.strip()) for x in text.split(",") if x.strip().isdigit()]')
put('w6d3t02','def summary(scores):\n    return f"n={len(scores)} avg={sum(scores)/len(scores):.1f} max={max(scores)}" if scores else "нет данных"')
put('w6d3t03','def is_palindrome(s):\n    s=s.lower().replace(" ","")\n    return s==s[::-1]')
put('w6d3t04','def count_vowels(text):\n    return sum(c in "aeiouаеёиоуыэюя" for c in text.lower())')
put('w6d3t05','def initials(full_name):\n    return "".join(x[0].upper()+"." for x in full_name.split())')
put('w6d3t06','def average(nums):\n    return round(sum(nums)/len(nums),2) if nums else None')
put('w6d3t07','def password_problems(p):\n    result=[]\n    for failed,message in [(len(p)<8,"short"),(not any(c.isdigit() for c in p),"no digit"),(not any("A"<=c<="Z" for c in p),"no upper"),(not any("a"<=c<="z" for c in p),"no lower")]:\n        if failed: result.append(message)\n    return result')
put('w6d3t08','def report(names,scores):\n    return ", ".join(f"{n}:{s}" for n,s in sorted(zip(names,scores),key=lambda p:(-p[1],p[0])))')
put('w6d4t02','def compress(s):\n    result=[]; i=0\n    while i<len(s):\n        j=i+1\n        while j<len(s) and s[j]==s[i]: j+=1\n        result.append(s[i]+str(j-i)); i=j\n    return "".join(result)')
put('w6d4t05','def single(nums):\n    result=0\n    for x in nums: result^=x\n    return result')
put('w6d5t02','def bonus(q):\n    return 1000 if q>=90 else 0\ndef total_bonus(qualities):\n    return sum(bonus(q) for q in qualities)')
def io(key,code): put(key,code)
for key in ['w1d1t01','w1d1t04','w1d4t03']:
    io(key,'a=int(input())\nb=int(input())\nprint(a+b)')
io('w1d1t02','n=int(input())\nprint(n//60,n%60)')
io('w1d1t03','s=input()\nprint(s)\nprint(len(s))')
io('w1d1tb2','n=int(input())\nprint(n//100+n//10%10+n%10)')
io('w1d1t05','h=int(input())\nm=int(input())\nn=int(input())\nt=(h*60+m+n)%1440\nprint(t//60,t%60)')
io('w1d1t06','low=int(input())\nhigh=int(input())\nprint((high+1)//2-low//2)')
io('w1d1t07','h=int(input())\nm=int(input())\na=abs((h%12)*30+m*0.5-m*6)\nprint(min(a,360-a))')
io('w1d1tp','name=input()\ncity=input()\nbalance=int(input())\nprint(name)\nprint(city)\nprint(balance)')
io('w1d2t01','n=int(input())\nif n<0: print("NEGATIVE")\nelif n==0: print("ZERO")\nelse: print("POSITIVE")')
io('w1d2t02','s=input()\nif 2<=len(s)<=20: print("YES")\nelse: print("NO")')
io('w1d2t03','n=int(input())\nif n>=100: print("GOLD")\nelif n>=50: print("SILVER")\nelse: print("NONE")')
for key in ['w1d2t04','w1d4t02']:
    io(key,'b=int(input())\na=int(input())\nif 0<a<=b: print(b-a)\nelse: print("DENY")')
io('w1d2tb1','n=int(input())\ne=int(input())\nif n>=10: print("PLAN")\nif e==0: print("CLEAN")\nif n<10 and e!=0: print("NONE")')
io('w1d2tb2','role=input()\nif role=="admin" or role=="supervisor": print("YES")\nelse: print("NO")')
io('w1d2t05','n=int(input())\nif n%2==0: print(n)\nelse: print(n*2)')
io('w1d2t06','l=int(input())\nw=int(input())\nh=int(input())\nm=int(input())\nb=l>=10000 or w>=10000 or h>=10000 or l*w*h>=1000000000\na=m>=100\nif b and a: print("BOTH")\nelif b: print("BULKY")\nelif a: print("HEAVY")\nelse: print("NEITHER")')
io('w1d2t07','''
a=int(input()); b=int(input()); c=int(input()); d=int(input()); e=int(input()); f=int(input())
rook=(a==e and not (c==a and min(b,f)<d<max(b,f))) or (b==f and not (d==b and min(a,e)<c<max(a,e)))
bishop=abs(c-e)==abs(d-f) and not (abs(c-a)==abs(d-b) and min(c,e)<a<max(c,e) and min(d,f)<b<max(d,f))
if rook or bishop: print(1)
else: print(2)
''')
io('w1d2tp','role=input()\nactive=int(input())\nif active==1 and (role=="admin" or role=="supervisor"): print("ALLOW")\nelse: print("DENY")')
io('w1d3t01','a=input(); b=input(); c=input()\nif len(a)<len(b) and len(a)<len(c): print(a)\nelif len(b)<len(c): print(b)\nelse: print(c)\nif len(a)>len(b) and len(a)>len(c): print(a)\nelif len(b)>len(c): print(b)\nelse: print(c)')
io('w1d3t02','a=len(input()); b=len(input()); c=len(input())\nif 3*(a+b+c-min(a,b,c)-max(a,b,c))==a+b+c: print("YES")\nelse: print("NO")')
io('w1d3t03','r=int(input()); n=int(input()); b=int(input())\nprint(b+r*n)')
io('w1d3t04','m=float(input()); p=float(input())\nprint(m*(1+p/100))')
io('w1d3t05','x=int(input()); y=int(input()); a=int(input()); b=int(input())\nif abs(x-a)==abs(y-b): print("YES")\nelse: print("NO")')
io('w1d3tb1','a=int(input()); b=int(input()); c=int(input()); d=int(input())\nl=max(a,c); r=min(b,d)\nif l>r: print("пустое множество")\nelif l==r: print(l)\nelse: print(l,r)')
io('w1d3t06','c=float(input())\nprint(c+273.15,c*1.8+32)')
io('w1d3t07','a=int(input()); b=int(input()); c=int(input()); d=int(input()); e=int(input()); f=int(input()); g=int(input()); h=int(input())\noverlap=max(0,min(c,g)-max(a,e))*max(0,min(d,h)-max(b,f))\nprint((c-a)*(d-b)+(g-e)*(h-f)-overlap)')
for key in ['w1d3tp','w1d4tp']:
    io(key,'b=int(input()); delta=int(input())\nif b+delta<0:\n    print("DENY"); print(b)\nelse:\n    print("OK"); print(b+delta)')
io('w1d4t01','n=int(input())\nif n<0: print("MINUS")\nelif n==0: print("ZERO")\nelse: print("PLUS")')
io('w1d4tb1','n=int(input())\nfor i in range(1,n+1): print(i,"READY")')
io('w1d4tb2','m=float(input()); p=float(input()); n=int(input())\nfor i in range(1,n+1):\n    print(i,m); m=m*(1+p/100)')
io('w1d4t05','n=int(input())\nif n>=90: print("A")\nelif n>=70: print("B")\nelif n>=50: print("C")\nelse: print("F")')
io('w1d4t06','y=int(input())\nif y%400==0 or y%4==0 and y%100!=0: print("YES")\nelse: print("NO")')
io('w1d4t07','''
d=int(input()); m=int(input()); y=int(input())
days=31
if m==4 or m==6 or m==9 or m==11: days=30
elif m==2:
    days=28
    if y%400==0 or y%4==0 and y%100!=0: days=29
if d<days: d+=1
else:
    d=1
    if m<12: m+=1
    else: m=1; y+=1
print(d,m,y)
''')
io('w1d5t01','b=int(input()); n=int(input()); r=int(input())\nif n>=10: b+=5\nprint(b+n*r)')
io('w1d5t02','age=int(input()); role=input()\nif age<18: print("MINOR")\nelif role=="operator": print("STAFF")\nelse: print("OTHER")')
io('w1d5t03','a=input(); x=int(input()); b=input(); y=int(input())\nif x>y: print(a)\nelse: print(b)')
io('w1d5tb1','m=16.0\nfor i in range(1,5):\n    print(i,m); m*=1.5')
io('w1d5t04','n=int(input()); k=int(input())\nbuses=(n+k-1)//k\nif n==0: print(0,0)\nelse: print(buses,buses*k-n)')
io('w1d5t05','''
a=float(input()); b=float(input()); c=float(input())
high=max(a,b,c); low=min(a,b,c); mid=a+b+c-high-low
if low<=0 or low+mid<=high: print('NONE')
else:
    if a==b==c: kind='EQUILATERAL'
    elif a==b or b==c or a==c: kind='ISOSCELES'
    else: kind='SCALENE'
    if low*low+mid*mid==high*high: angle='RIGHT'
    elif low*low+mid*mid>high*high: angle='ACUTE'
    else: angle='OBTUSE'
    print(kind,angle)
''')
io('w1d5tp','name=input(); role=input(); active=int(input()); b=int(input()); delta=int(input())\nif not 2<=len(name)<=20: print("INVALID_NAME"); print(b)\nelif active!=1 or (role!="admin" and role!="supervisor"): print("DENY_ACCESS"); print(b)\nelif b+delta<0: print("DENY_BALANCE"); print(b)\nelse: print("OK"); print(b+delta)')

io('w2d1t01','n=int(input())\nfor x in range(n,0,-1): print(x)\nprint("старт")')
io('w2d1t02','n=int(input())\nfor k in range(1,11): print(n,"x",k,"=",n*k)')
io('w2d1t03','n=int(input())\nfor x in range(2,n+1,2): print(x,end=" ")')
io('w2d1t04','n=int(input())\nfor x in range(1,n+1): print(x*x)')
io('w2d1t05','n=int(input())\nfor x in range(1,n+1):\n    if x%15==0: print("FizzBuzz")\n    elif x%3==0: print("Fizz")\n    elif x%5==0: print("Buzz")\n    else: print(x)')
io('w2d1t06','n=int(input())\nfor row in range(1,n+1):\n    for x in range(1,row+1): print(x,end=" ")\n    print()')
io('w2d1t07','n=int(input())\nfor d in range(1,n+1):\n    if n%d==0: print(d,end=" ")')
io('w2d1t08','a=int(input()); b=int(input()); k=int(input()); count=0\nfor x in range(a,b+1):\n    if x%k==0: print(x,end=" "); count+=1\nif count==0: print("NONE")')
io('w2d1t09','n=int(input())\nfor row in range(n):\n    width=n-2*abs(row-n//2)\n    print(" "*((n-width)//2)+"*"*width)')
io('w2d1tp','n=int(input())\nfor i in range(1,n+1): print("SHIFT",i)\nprint("SHIFTS",n)')
io('w2d2t01','limit=int(input()); n=int(input()); total=0; count=0\nfor _ in range(n):\n    x=int(input()); total+=x\n    if x>=limit: count+=1\nprint(total); print(count)')
io('w2d2t03','n=int(input()); total=0\nfor _ in range(n): total+=int(input())\nprint(total)')
io('w2d2t04','n=int(input()); count=0\nfor _ in range(n):\n    if int(input())%2==0: count+=1\nprint(count)')
io('w2d2t05','n=int(input()); result=1\nfor x in range(1,n+1): result*=x\nprint(result)')
io('w2d2t06','n=int(input()); m=int(input()); result=0\nfor x in range(1,n+1):\n    if x%m==0: result-=x\n    else: result+=x\nprint(result)')
io('w2d2t07','n=int(input()); total=0\nfor day in range(n): total+=day//7+1+day%7\nprint(total)')
io('w2d2t08','n=int(input()); a=0; b=1; c=1\nfor _ in range(n): a,b,c=b,c,a+b+c\nprint(a)')
io('w2d2t09','n=int(input()); total=0\nfor a in range(1,n+1):\n    for b in range(1,n+1):\n        c=int((a*a+b*b)**0.5)\n        if c<=n and c*c==a*a+b*b: total+=1\nprint(total)')
io('w2d2tp','n=int(input()); total=norm=0\nfor _ in range(n):\n    x=int(input()); total+=x\n    if x>=8: norm+=1\nprint("SHIFTS",n); print("TOTAL",total); print("NORM",norm)')
io('w2d3t01','n=int(input()); best=int(input()); index=1\nfor i in range(2,n+1):\n    x=int(input())\n    if x<best: best=x; index=i\nprint(best,index)')
io('w2d3t03','n=int(input()); count=total=0\nfor _ in range(n):\n    x=int(input())\n    if x>0: count+=1; total+=x\nprint(count,total)')
io('w2d3t04','n=int(input()); best=int(input())\nfor _ in range(n-1):\n    x=int(input())\n    if x>best: best=x\nprint(best)')
io('w2d3t05','limit=int(input()); n=int(input()); count=0\nfor _ in range(n):\n    x=int(input())\n    if x>limit: print(x); count+=1\nif count==0: print("NONE")')
io('w2d4t01','n=int(input()); count=total=0\nfor _ in range(n):\n    x=int(input())\n    if 1<=x<=12: count+=1; total+=x\nprint(count); print(total)\nif count: print(f"{total/count:.2f}")\nelse: print("нет данных")')
io('w2d4t03','n=int(input()); total=0\nfor _ in range(n): total+=float(input())\nprint(f"{total/n:.1f}")')
io('w2d4t04','p=int(input()); d=int(input())\nprint(f"{d*100/p:.1f}%")')
io('w2d4t05','rate=int(input()); n=int(input()); total=0\nfor _ in range(n): total+=int(input())\nprint(total*rate)')
io('w2d4t06','n=int(input()); total=0\nfor _ in range(n): total+=int(input())\nprint(total//60,"ч",total%60,"мин")')
io('w2d4t08','rate=int(input()); n=int(input()); total=0\nfor _ in range(n):\n    h=int(input()); total+=(min(h,8)+max(0,h-8)*1.5)*rate\nprint(f"{total:.2f}")')
io('w2d4t09','money=int(input()); children=int(input())\nif money<children: print(-1)\nelse:\n    remaining=money-children\n    eight=min(children,remaining//7)\n    rest=remaining-eight*7\n    if eight==children and rest: eight-=1\n    elif eight==children-1 and rest==3: eight-=1\n    print(eight)')
io('w2d5t01','limit=int(input()); n=int(input()); total=count=above=0\nfor _ in range(n):\n    x=int(input())\n    if 0<=x<=100:\n        total+=x; count+=1\n        if x>limit: above+=1\nprint(count)\nif count: print(f"{total/count:.1f}")\nelse: print("нет данных")\nprint(above)')
io('w2d5t03','n=int(input()); k=int(input()); total=0\nfor _ in range(n):\n    x=int(input())\n    if x%k==0: total+=x\nprint(total)')
io('w2d5t04','n=int(input()); low=None; count=0\nfor _ in range(n):\n    x=int(input())\n    if low is None or x<low: low=x\n    if x<0: count+=1\nprint(count,low)')
io('w2d5t05','n=int(input()); count=0\nfor x in range(1,n+1):\n    total=0; value=x\n    while value: total+=value%10; value//=10\n    if total%2==0: count+=1\nprint(count)')
io('w2d5t06','n=int(input()); p=int(input()); best=length=start=0\nfor day in range(1,n+1):\n    x=int(input())\n    if x>=p:\n        length+=1\n        if length>best: best=length; start=day-length+1\n    else: length=0\nprint(best,start)')
for d in [3,4,5]:
    code='''
n=int(input()); valid=invalid=total=norm=streak=best_streak=0; maximum=None; best_day=None
for i in range(1,n+1):
    h=int(input())
    if 0<=h<=24:
        valid+=1; total+=h
        if maximum is None or h>maximum: maximum=h; best_day=i
        if h>=8: norm+=1; streak+=1; best_streak=max(best_streak,streak)
        else: streak=0
    else: invalid+=1; streak=0
print('SHIFTS',n); print('VALID',valid); print('INVALID',invalid); print('TOTAL',total); print('NORM',norm)
'''
    if d>=4: code+="\nprint('AVG',format(total/valid,'.1f') if valid else '-')"
    code+="\nprint('MAX',maximum if maximum is not None else '-')"
    if d==5: code+="\nprint('BEST',best_day if best_day is not None else '-'); print('STREAK',best_streak)"
    io(f'w2d{d}tp',code)
io('w3d1t01','amount=int(input()); p=int(input()); goal=int(input()); years=0\nwhile amount<goal: amount=amount*(100+p)//100; years+=1\nprint(years,amount)')
io('w3d1t03','n=int(input()); x=1\nwhile x<=n: print(x,end=" "); x*=2')
io('w3d1t04','n=int(input()); count=0\nwhile n:\n    n=n//2 if n%2==0 else n-1; count+=1\nprint(count)')
io('w3d1t05','limit=int(input()); total=count=0\nwhile total<=limit: count+=1; total+=count\nprint(count,total)')
io('w3d1t06','n=int(input()); step=int(input())\nwhile n>0: print(n,end=" "); n-=step')
io('w3d1t07','a=int(input()); b=int(input()); count=0\nwhile a and b:\n    if a>=b: a-=b\n    else: b-=a\n    count+=1\nprint(count)')
io('w3d1t08','n=int(input()); d=2\nwhile d*d<=n and n%d: d+=1\nprint(d if n%d==0 else n)')
io('w3d1t09','n=int(input()); best=length=-1\nfor start in range(1,n+1):\n    x=start; count=0\n    while x!=1:\n        x=x//2 if x%2==0 else 3*x+1; count+=1\n    if count>length: best=start; length=count\nprint(best,length)')
io('w3d1tp','b=int(input()); daily=int(input()); goal=int(input()); days=0\nwhile b<goal: b+=daily; daily+=1; days+=1\nprint("DAYS",days); print("BALANCE",b)')
io('w3d2t01','total=count=0; x=int(input())\nwhile x!=-1: total+=x; count+=1; x=int(input())\nif count: print(total,count)\nelse: print("нет данных")')
io('w3d2t02','best=None; count=0; x=int(input())\nwhile x!=-1:\n    if best is None or x>best: best=x; count=1\n    elif x==best: count+=1\n    x=int(input())\nif best is None: print("нет данных")\nelse: print(best,count)')
io('w3d2t03','count=0\nwhile input()!="STOP": count+=1\nprint(count)')
io('w3d2t04','positive=negative=0; x=int(input())\nwhile x!=0:\n    if x>0: positive+=1\n    else: negative+=1\n    x=int(input())\nprint(positive,negative)')
io('w3d2t05','last=None; x=int(input())\nwhile x!=-1: last=x; x=int(input())\nprint("нет данных" if last is None else last)')
io('w3d2t06','for attempt in range(1,4):\n    if input()=="python": print("OK",attempt); break\nelse: print("LOCK")')
io('w3d2t07','previous=None; best=None; x=int(input())\nwhile x!=-1:\n    if previous is not None and (best is None or previous+x>best): best=previous+x\n    previous=x; x=int(input())\nprint("нет данных" if best is None else best)')
io('w3d2t08','previous=None; count=0; x=int(input())\nwhile x!=-1:\n    if previous is not None and x>previous: count+=1\n    previous=x; x=int(input())\nprint(count)')
io('w3d2t09','previous=None; length=total=best=best_total=0; x=int(input())\nwhile x!=-1:\n    if previous is not None and x>previous: length+=1; total+=x\n    else: length=1; total=x\n    if length>best: best=length; best_total=total\n    previous=x; x=int(input())\nprint(best,best_total)')
io('w3d2tp','total=count=0; s=input()\nwhile s!="END": total+=int(s); count+=1; s=input()\nprint("COUNT",count); print("SUM",total)')
io('w3d3t02','n=int(input()); x=n; rev=0\nwhile x: rev=rev*10+x%10; x//=10\nprint("YES" if n==rev else "NO")')
io('w3d3t03','n=int(input()); total=0; product=1\nwhile n: total+=n%10; product*=n%10; n//=10\nprint(product-total)')
io('w3d3t04','n=int(input()); count=0\nif n==0: count=1\nwhile n:\n    if n%10%2==0: count+=1\n    n//=10\nprint(count)')
io('w3d3t05','n=int(input()); count=1\nwhile n>=10: count+=1; n//=10\nprint(n,count)')
io('w3d3t06','n=int(input())\nwhile n>=10:\n    total=0\n    while n: total+=n%10; n//=10\n    n=total\nprint(n)')
io('w3d3t07','n=int(input()); sign=-1 if n<0 else 1; n=abs(n); rev=0\nwhile n: rev=rev*10+n%10; n//=10\nprint(sign*rev)')
io('w3d3t08','n=int(input())\nwhile n!=1 and n!=4:\n    total=0\n    while n: total+=(n%10)**2; n//=10\n    n=total\nprint("YES" if n==1 else "NO")')
io('w3d3t09','n=int(input()); found=False\nfor k in range(n+1):\n    x=k; rev=0\n    while x: rev=rev*10+x%10; x//=10\n    if k+rev==n: found=True; break\nprint("YES" if found else "NO")')
io('w3d3tp','count=0; s=input()\nwhile s!="END":\n    n=int(s); check=n%10; n//=10; total=0\n    while n: total+=n%10; n//=10\n    print("OK" if total%10==check else "BAD"); count+=1; s=input()\nprint("CHECKED",count)')
io('w3d4t01','total=skipped=0\nwhile True:\n    x=int(input())\n    if x==-1: break\n    if not 0<=x<=100: skipped+=1; continue\n    total+=x\nprint(total); print(skipped)')
io('w3d4t03','n=int(input()); first=0\nfor i in range(1,n+1):\n    if int(input())<0: first=i; break\nprint(first)')
io('w3d4t04','n=int(input()); d=2\nwhile d*d<=n and n%d: d+=1\nprint("YES" if d*d>n else "NO")')
io('w3d4t05','total=0\nwhile True:\n    x=int(input())\n    if x==0: break\n    if x<0: continue\n    total+=x\nprint(total)')
io('w3d4t06','n=int(input())\nfor x in range(2,n+1):\n    d=2\n    while d*d<=x and x%d: d+=1\n    if d*d>x: print(x,end=" ")')
io('w3d4t08','n=int(input()); count=0; found=False\nfor _ in range(n):\n    x=int(input()); count=count+1 if x%2 else 0\n    if count==3: found=True; break\nprint("YES" if found else "NO")')
io('w3d4t09','n=int(input()); d=2; result=""\nwhile d*d<=n:\n    count=0\n    while n%d==0: n//=d; count+=1\n    if count:\n        if result: result+=" * "\n        result+=str(d)\n        if count>1: result+="^"+str(count)\n    d+=1\nif n>1:\n    if result: result+=" * "\n    result+=str(n)\nprint(result)')
io('w3d4tp','valid=skipped=total=0\nwhile True:\n    s=input()\n    if s=="END" or s=="STOP": break\n    x=int(s)\n    if not 0<=x<=100: skipped+=1; continue\n    valid+=1; total+=x\nprint("VALID",valid); print("SKIPPED",skipped); print("SUM",total)')
io('w3d5t01','count=streak=best_streak=0; best=None; x=int(input())\nwhile x!=-1:\n    if 0<=x<=100:\n        count+=1; best=x if best is None else max(best,x)\n        streak=streak+1 if x>=60 else 0\n    else: streak=0\n    best_streak=max(best_streak,streak); x=int(input())\nprint(count); print("нет" if best is None else best); print(best_streak)')
io('w3d5t03','total=0; n=int(input())\nwhile n!=-1:\n    while n: total+=n%10; n//=10\n    n=int(input())\nprint(total)')
io('w3d5t04','n=int(input())\nwhile n%2==0: n//=2\nprint("YES" if n==1 else "NO")')
io('w3d5t05','a=int(input()); b=int(input()); product=a*b\nwhile b: a,b=b,a%b\nprint(a,product//a)')
io('w3d5t06','n=int(input()); count=0\nfor x in range(1,n+1):\n    v=x; decimal=0\n    while v: decimal=decimal*10+v%10; v//=10\n    if decimal!=x: continue\n    v=x; binary=0\n    while v: binary=binary*2+v%2; v//=2\n    if binary==x: count+=1\nprint(count)')
io('w3d5tp','valid=invalid=total=streak=best_streak=0; best=None\nwhile True:\n    s=input()\n    if s=="END": break\n    x=int(s)\n    if 0<=x<=100:\n        valid+=1; total+=x; best=x if best is None else max(best,x)\n        streak=streak+1 if x>=60 else 0\n    else: invalid+=1; streak=0\n    best_streak=max(best_streak,streak)\nprint("VALID",valid); print("INVALID",invalid); print("SUM",total)\nprint("AVG",format(total/valid,".1f") if valid else "-"); print("BEST",best if best is not None else "-"); print("STREAK",best_streak)')
io('w4d1t01','s=input()\nprint(s[0]); print(s[-1]); print(s[:3]); print(s[::-1])')
io('w4d1t03','s=input(); n=len(s)\nprint(s[n//2:n//2+1] if n%2 else s[n//2-1:n//2+1])')
io('w4d1t04','s=input()\nprint(s[::2]); print(s[1::2])')
io('w4d1t05','s=input(); mid=len(s)//2\nprint(s[mid:]+s[:mid])')
io('w4d1t06','s=input(); k=int(input())\nif s: k%=len(s)\nprint(s[k:]+s[:k])')
io('w4d1t07','s=input()\nprint("+7 ("+s[1:4]+") "+s[4:7]+"-"+s[7:9]+"-"+s[9:])')
io('w4d1t08','s=input(); k=int(input())\nprint(s[:k][::-1]+s[k:])')
io('w4d1t09','s=input(); best=""; start=len(s)\nfor center in range(2*len(s)-1):\n    lo=center//2; hi=lo+center%2\n    while lo>=0 and hi<len(s) and s[lo]==s[hi]:\n        if hi-lo+1>len(best) or hi-lo+1==len(best) and lo<start: best=s[lo:hi+1]; start=lo\n        lo-=1; hi+=1\nprint(best)')
io('w4d1tp','first=input(); last=input()\nprint(last[:6]+"."+first[0])')
io('w4d2t01','s=input(); count=0\nfor c in s:\n    if c in "аеёиоуыэюяАЕЁИОУЫЭЮЯ": count+=1\nprint(count)')
io('w4d2t03','s=input(); count=total=0\nfor c in s:\n    if "0"<=c<="9": count+=1; total+=int(c)\nprint(count,total)')
io('w4d2t04','a=input(); b=input(); result=""\nfor i in range(max(len(a),len(b))):\n    if i<len(a): result+=a[i]\n    if i<len(b): result+=b[i]\nprint(result)')
io('w4d2t05','jewels=input(); stones=input(); count=0\nfor c in stones:\n    if c in jewels: count+=1\nprint(count)')
io('w4d2t06','result=""\nfor c in input(): result+="[.]" if c=="." else c\nprint(result)')
io('w4d2t07','s=input(); i=0; result=""\nwhile i<len(s):\n    j=i+1\n    while j<len(s) and s[j]==s[i]: j+=1\n    result+=s[i]\n    if j-i>1: result+=str(j-i)\n    i=j\nprint(result)')
io('w4d2t08','balance=count=0\nfor c in input():\n    balance+=1 if c=="L" else -1\n    if balance==0: count+=1\nprint(count)')
io('w4d2t09','s=input(); lo=best=0\nfor hi in range(len(s)):\n    while s[hi] in s[lo:hi]: lo+=1\n    best=max(best,hi-lo+1)\nprint(best)')
io('w4d2tp','s=input(); count=0\nfor c in s:\n    if not ("a"<=c<="z" or "0"<=c<="9" or c in "._"): count+=1\nif not s: print("EMPTY")\nelif count: print("BAD",count)\nelse: print("OK")')
io('w4d3t01','s=input(); clean=s.strip().lower()\nif not clean: print("пустой логин")\nelse: print(clean); print("изменён" if clean!=s else "без изменений")')
io('w4d3t03','s=input(); old=input(); new=input()\nprint(s.replace(old,new)); print(s.count(old))')
io('w4d3t04','s=input().rstrip(); count=0\nfor c in s[::-1]:\n    if c==" ": break\n    count+=1\nprint(count)')
io('w4d3t05','s=input().lower()\nprint("REPORT" if s.startswith("report_") and s.endswith(".csv") else "OTHER")')
io('w4d3t06','s=input(); pattern=input(); first=s.find(pattern)\nprint(first); print("YES" if first>=0 and s.find(pattern,first+1)>=0 else "NO")')
io('w4d3t07','print(" ".join(w.lower() if len(w)<=2 else w.capitalize() for w in input().split(" ")))')
io('w4d3t08','s="".join(c.lower() for c in input() if c.isalnum())\nprint("YES" if s==s[::-1] else "NO")')
io('w4d3t09','s=input().lstrip(); i=0; sign=1; value=0\nif s and s[0] in "+-":\n    sign=-1 if s[0]=="-" else 1; i=1\nwhile i<len(s) and "0"<=s[i]<="9": value=value*10+int(s[i]); i+=1\nprint(max(-2147483648,min(2147483647,sign*value)))')
io('w4d3tp','first=input().strip().lower(); last=input().strip().lower()\nprint(last[:6]+"."+first[0] if first and last else "EMPTY")')
io('w4d4t01','parts=input().split(";")\nif len(parts)!=3: print("неверный формат")\nelif not parts[1].strip().isdigit() or not parts[2].strip().isdigit(): print("неверное число")\nelse: print(f"{parts[0].strip()}: {int(parts[1])} ч, качество {int(parts[2])}")')
io('w4d4t03','print(sum(int(x) for x in input().split()))')
io('w4d4t04','print(len(input().split()))')
io('w4d4t05','print(" ".join(input().split()[::-1]))')
io('w4d4t06','parts=input().split()\nprint(" ".join(x[0].upper()+"." for x in parts[:-1])+" "+parts[-1])')
io('w4d4t07','a=input().split("."); b=input().split("."); result=0\nfor i in range(max(len(a),len(b))):\n    x=int(a[i]) if i<len(a) else 0; y=int(b[i]) if i<len(b) else 0\n    if x!=y: result=1 if x>y else -1; break\nprint(result)')
io('w4d4t08','words=input().split(); best=""\nfor w in words:\n    if len(w)>len(best): best=w\nprint(best)')
io('w4d4t09','''
width=int(input()); words=input().split(); i=0
while i<len(words):
    j=i; length=0
    while j<len(words) and length+len(words[j])+(j-i)<=width: length+=len(words[j]); j+=1
    count=j-i
    if j==len(words) or count==1: line=' '.join(words[i:j]).ljust(width)
    else:
        spaces=width-length; base=spaces//(count-1); extra=spaces%(count-1); line=''
        for k in range(i,j):
            line+=words[k]
            if k<j-1: line+=' '*(base+(k-i<extra))
    print('|'+line+'|'); i=j
''')
login='''
parts=line.split()
if len(parts)!=2: result='BAD FORMAT'
elif any(not ('a'<=c.lower()<='z') for part in parts for c in part): result='BAD CHARS'
else: result=parts[1][:6].lower()+'.'+parts[0][0].lower()
'''
io('w4d4tp','line=input()\n'+login+'\nprint(result)')
io('w4d5t03','a=input(); b=input(); good=len(a)==len(b)\nfor c in a:\n    if a.count(c)!=b.count(c): good=False; break\nprint("YES" if good else "NO")')
io('w4d5t04','note=input(); magazine=input(); good=True\nfor c in note:\n    if note.count(c)>magazine.count(c): good=False; break\nprint("YES" if good else "NO")')
io('w4d5t05','s=input(); symbols="IVXLCDM"; values=[1,5,10,50,100,500,1000]; total=0\nfor i,c in enumerate(s):\n    value=values[symbols.index(c)]\n    if i+1<len(s) and value<values[symbols.index(s[i+1])]: total-=value\n    else: total+=value\nprint(total)')
io('w4d5t06','n=int(input()); values=[1000,900,500,400,100,90,50,40,10,9,5,4,1]; symbols="M CM D CD C XC L XL X IX V IV I".split(); result=""\nfor value,symbol in zip(values,symbols):\n    while n>=value: result+=symbol; n-=value\nprint(result)')
io('w4d5tp','ok=bad=0\nwhile True:\n    line=input()\n    if line=="END": break\n'+textwrap.indent(login.strip(),'    ')+'\n    if result in ["BAD FORMAT","BAD CHARS"]: print(result); bad+=1\n    else: print("OK",result); ok+=1\nprint("OK",ok,"BAD",bad)')
io('w5d1t01','n=int(input()); total=0\nfor i in range(1,n+1):\n    x=int(input()); total+=x; print(f"{i}. {x}")\nif n: print(f"всего: {n}, сумма: {total}")\nelse: print("список пуст")')
io('w5d2t01','n=int(input()); items=[]\nfor _ in range(n):\n    action,x=input().split()\n    if action=="add": items.append(x)\n    elif x in items: items.remove(x)\n    else: print("нет",x)\nprint(" ".join(items) if items else "пусто")')
io('w5d1tp','n=int(input())\nfor i in range(1,n+1):\n    name,score=input().split(); print(f"{i}. {name} {int(score)}")\nprint("TOTAL",n)')
io('w5d2tp','rows=[]\nwhile True:\n    parts=input().split()\n    if parts[0]=="END": break\n    if parts[0]=="ADD": rows.append([parts[1],int(parts[2])])\n    else:\n        index=next((i for i,r in enumerate(rows) if r[0]==parts[1]),None)\n        if index is None: print("NO",parts[1])\n        else: rows.pop(index)\nif rows:\n    for name,score in rows: print(name,score)\nelse: print("EMPTY")')
io('w5d3tp','rows=[]\nwhile True:\n    p=input().split()\n    if p[0]=="END": break\n    if p[0]=="ADD": rows.append([p[1],int(p[2])])\n    elif p[0]=="FIND":\n        r=next((r for r in rows if r[0]==p[1]),None)\n        print("NO "+p[1] if r is None else f"{r[0]} {r[1]}")\n    else:\n        names=[r[0] for r in rows if r[1]>=int(p[1])]\n        print(" ".join(names) if names else "NONE")')
io('w5d4tp','rows=[]\nwhile True:\n    p=input().split()\n    if p[0]=="END": break\n    if p[0]=="ADD": rows.append([p[1],int(p[2])])\n    elif not rows: print("EMPTY")\n    else:\n        for name,score in sorted(rows,key=lambda r:(-r[1],r[0]))[:int(p[1])]: print(name,score)')
io('w5d5tp','''
rows=[]
while True:
    p=input().split()
    if p[0]=='END': break
    index=next((i for i,r in enumerate(rows) if len(p)>1 and r[0]==p[1]),None)
    if p[0]=='ADD':
        if index is None: rows.append([p[1],int(p[2])]); print('ADDED',p[1])
        else: rows[index][1]=int(p[2]); print('UPDATED',p[1])
    elif p[0]=='DEL':
        if index is None: print('NO',p[1])
        else: rows.pop(index); print('DELETED',p[1])
    elif p[0]=='FIND':
        if index is None: print('NO',p[1])
        else: print(*rows[index])
    elif p[0]=='TOP':
        if not rows: print('EMPTY')
        else:
            for row in sorted(rows,key=lambda r:(-r[1],r[0]))[:int(p[1])]: print(*row)
    elif not rows: print('COUNT 0 AVG -')
    else: print(f'COUNT {len(rows)} AVG {sum(r[1] for r in rows)/len(rows):.1f}')
''')
io('w6d4t01','words=input().split()\nif not words: print("нет слов")\nelse:\n    best=max(words,key=len); print(best,len(best))')
put('w6d2tp',SOL['w6d1tp']+'\ndef reward(score,streak=0,rate=10):\n    if not validate_score(score): return 0\n    amount=3*rate if score>=90 else 2*rate if score>=75 else rate if score>=60 else 0\n    return amount+(rate if streak>=3 and amount>0 else 0)')
put('w6d3tp','def parse_line(line):\n    parts=line.split(";")\n    if len(parts)!=2: return None\n    name=parts[0].strip(); value=parts[1].strip()\n    if not name or not value.isdigit(): return None\n    score=int(value)\n    return [name,score] if 0<=score<=100 else None')
put('w6d4tp','def summary(records):\n    if not records: return "EMPTY"\n    best=max(records,key=lambda r:r[1])\n    return f"COUNT {len(records)} AVG {sum(r[1] for r in records)/len(records):.1f} BEST {best[0]}"')
put('w6d5tp',SOL['w6d3tp']+'\n'+SOL['w6d4tp']+'\ndef process(lines,limit):\n    records=[parse_line(line) for line in lines]\n    valid=[r for r in records if r is not None]\n    below=", ".join(r[0] for r in valid if r[1]<limit)\n    return [f"ACCEPTED {len(valid)}",f"REJECTED {len(lines)-len(valid)}",summary(valid),"BELOW "+(below if below else "-")]')
io('w6d5t01',SOL['w6d3tp']+'''
limit=int(input()); n=int(input()); valid=[]
for _ in range(n):
    record=parse_line(input())
    if record is not None: valid.append(record)
print(f'принято: {len(valid)}'); print(f'отклонено: {n-len(valid)}')
if valid:
    print(f'средний балл: {sum(r[1] for r in valid)/len(valid):.1f}')
    best=max(valid,key=lambda r:r[1]); print(f'лучший: {best[0]} ({best[1]})')
else: print('средний балл: нет данных'); print('лучший: нет')
below=', '.join(r[0] for r in valid if r[1]<limit)
print('ниже порога: '+(below if below else 'нет'))
''')
SOL['w1d3t03']='b=int(input()); r=int(input()); n=int(input())\nprint(b+r*n)\n'
SOL['w4d4t06']=SOL['w4d4t06'].replace('x[0].upper()','x[0]')
SOL['w6d2t06']=SOL['w6d2t06'].replace('def check():','def check(a,b):').replace('return [add_item(1),add_item(2),add_item(3,[10])]','return [add_item(a),add_item(b),add_item(b,[a])]')
SOL['w6d2t07']=SOL['w6d2t07'].replace('return [[a() for _ in range(n)],b()]','return [a() for _ in range(n)]+[b()]')
SOL['w6d5tp']=SOL['w6d5tp'].replace('below=", ".join','below=",".join')
# Полный базовый курс (03.11.2026): по две новые задачи в каждом обычном занятии недель 1–6.
put('w1d1t08','d = int(input())\nm = int(input())\ny = int(input())\nprint(d, m, y, sep=".")\nprint(y, m, d, sep="/")\n')
put('w1d1t09','r = int(input())\nk = int(input())\np = int(input())\ntotal = r * 100 + k\nnew = total * (100 - p) // 100\nprint(new // 100, new % 100)\n')
put('w1d2t08','h = int(input())\nif h < 6:\n    print("ночь")\nelif h < 12:\n    print("утро")\nelif h < 18:\n    print("день")\nelse:\n    print("вечер")\n')
put('w1d2t09','x1 = int(input())\ny1 = int(input())\nx2 = int(input())\ny2 = int(input())\nprint("YES" if (x1 + y1) % 2 == (x2 + y2) % 2 else "NO")\n')
put('w1d3t08','n = abs(int(input()))\nprint(n % 10, n // 10 % 10)\n')
put('w1d3t09','import math\na = float(input())\nb = float(input())\nc = math.hypot(a, b)\nprint(round(c, 2))\nprint(round(a + b + c, 2))\n')
put('w1d4t08','a = int(input())\nb = int(input())\nif b == 0:\n    print("division by zero")\nelse:\n    print(a // b, a % b)\n')
put('w1d4t09','a = int(input())\nb = int(input())\nc = int(input())\nd = int(input())\nleft, right = a * d, c * b\nprint("<" if left < right else ">" if left > right else "=")\n')
put('w2d1t10','n = int(input())\nfor i in range(1, n + 1):\n    if i < n:\n        print(i, end=", ")\n    else:\n        print(i)\n')
put('w2d1t11','h = int(input())\nw = int(input())\nfor row in range(h):\n    if row == 0 or row == h - 1:\n        print("#" * w)\n    else:\n        print("#" + " " * (w - 2) + "#")\n')
put('w2d2t10','n = int(input())\ns = 0\nfor k in range(1, n + 1):\n    s += 1 / k\nprint(round(s, 4))\n')
put('w2d2t11','n = int(input())\ns = 0\nfor d in range(1, n):\n    if n % d == 0:\n        s += d\nprint("YES" if s == n else "NO")\n')
put('w2d3t10','n = int(input())\nfound = False\nfor _ in range(n):\n    if int(input()) < 0:\n        found = True\nprint("YES" if found else "NO")\n')
put('w2d3t11','n = int(input())\nbest = None\ntimes = 0\nfor _ in range(n):\n    x = int(input())\n    if best is None or x > best:\n        best = x\n        times = 1\n    elif x == best:\n        times += 1\nprint(best, times)\n')
put('w2d4t10','n = int(input())\ntotal = 0\nfor _ in range(n):\n    total += int(input())\nprint(f"{total / n:.2f}")\n')
put('w2d4t11','n = int(input())\nkm = 0\nliters = 0\nfor _ in range(n):\n    km += int(input())\n    liters += int(input())\nprint(f"{liters * 100 / km:.1f}" if km else "-")\n')
put('w3d1t10','n = int(input())\np = 1\nwhile p * 2 <= n:\n    p *= 2\nprint(p)\n')
put('w3d1t11','n = int(input())\na, b = 1, 1\nindex = 1\nwhile a < n:\n    a, b = b, a + b\n    index += 1\nprint(index)\n')
put('w3d2t10','total = 0\ncount = 0\nx = int(input())\nwhile x != 0:\n    total += x\n    count += 1\n    x = int(input())\nprint(f"{total / count:.2f}" if count else "нет данных")\n')
put('w3d2t11','first = second = None\nx = int(input())\nwhile x != 0:\n    if first is None or x > first:\n        first, second = x, first\n    elif second is None or x > second:\n        second = x\n    x = int(input())\nprint(second)\n')
put('w3d3t10','n = int(input())\nbest = n % 10\nwhile n > 0:\n    best = max(best, n % 10)\n    n //= 10\nprint(best)\n')
put('w3d3t11','n = int(input())\nif n == 0:\n    print(0)\nelse:\n    bits = ""\n    while n > 0:\n        bits = str(n % 2) + bits\n        n //= 2\n    print(bits)\n')
put('w3d4t10','n = int(input())\nfor i in range(1, n + 1):\n    for j in range(1, n + 1):\n        print(i * j, end=" ")\n    print()\n')
put('w3d4t11','k = int(input())\ncount = 0\nfor h in range(24):\n    for m in range(60):\n        if h // 10 + h % 10 + m // 10 + m % 10 == k:\n            count += 1\nprint(count)\n')
put('w4d1t10','s = input()\nprint(s[::3])\nprint(s[::-1])\n')
put('w4d1t11','k = int(input())\ntext = input()\nresult = ""\nfor ch in text:\n    if "a" <= ch <= "z":\n        result += chr((ord(ch) - ord("a") + k) % 26 + ord("a"))\n    else:\n        result += ch\nprint(result)\n')
put('w4d2t10','s = input()\nch = input()\nresult = ""\nfor i, c in enumerate(s):\n    if c == ch:\n        result += str(i) + " "\nprint(result.strip() if result else -1)\n')
put('w4d2t11','a = input()\nb = input()\nprint(a if a < b else b)\nif a.lower() == b.lower():\n    print("равны")\nelse:\n    print(a if a.lower() < b.lower() else b)\n')
put('w4d3t10','for _ in range(3):\n    name = input()\n    score = int(input())\n    print(f"{name:<10}{score:>5}")\n')
put('w4d3t11','raw = input()\ndigits = ""\nfor ch in raw:\n    if ch.isdigit():\n        digits += ch\nif len(digits) == 11 and digits[0] in "78":\n    print("+7" + digits[1:])\nelse:\n    print("ERROR")\n')
put('w4d4t10','nums = list(map(int, input().split()))\nbest = max(nums)\nprint(best, nums.index(best) + 1)\n')
put('w4d4t11','s = input()\nallowed_local = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-"\nallowed_domain = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-."\nok = s.count("@") == 1\nif ok:\n    local, domain = s.split("@")\n    ok = (local != "" and all(ch in allowed_local for ch in local)\n          and "." in domain and not domain.startswith(".") and not domain.endswith(".")\n          and ".." not in domain and all(ch in allowed_domain for ch in domain))\nprint("YES" if ok else "NO")\n')
put('w5d1t10','def every_other(items):\n    return items[::2]\n')
put('w5d1t11','def pair_sums(a, b):\n    result = [x + y for x, y in zip(a, b)]\n    n = len(result)\n    return result + a[n:] + b[n:]\n')
put('w5d2t10','def insert_at(items, i, x):\n    result = items.copy()\n    result.insert(i, x)\n    return result\n')
put('w5d2t11','def remove_all(items, x):\n    count = items.count(x)\n    for _ in range(count):\n        items.remove(x)\n    return [count, items]\n')
put('w5d3t10','def flatten(matrix):\n    return [x for row in matrix for x in row]\n')
put('w5d3t11','def transpose(matrix):\n    rows, cols = len(matrix), len(matrix[0])\n    return [[matrix[r][c] for r in range(rows)] for c in range(cols)]\n')
put('w5d4t10','def sort_words(words):\n    return sorted(words, key=str.lower)\n')
put('w5d4t11','def rank(records):\n    ordered = sorted(records, key=lambda r: (-r[1], r[0]))\n    return [name for name, score in ordered]\n')
put('w6d1t10','def min_max(items):\n    return min(items), max(items)\n')
put('w6d1t11','def is_leap(year):\n    return year % 4 == 0 and year % 100 != 0 or year % 400 == 0\n\ndef days_in_month(month, year):\n    if month == 2:\n        return 29 if is_leap(year) else 28\n    if month in (4, 6, 9, 11):\n        return 30\n    return 31\n')
put('w6d2t10','def average_of(*nums):\n    if not nums:\n        return None\n    return round(sum(nums) / len(nums), 2)\n')
put('w6d2t11','def format_price(amount, currency="KZT", decimals=2):\n    return f"{amount:.{decimals}f} {currency}"\n')
put('w6d3t10','def digit_sum(n):\n    if n < 10:\n        return n\n    return n % 10 + digit_sum(n // 10)\n')
put('w6d3t11','def flatten_deep(items):\n    result = []\n    for x in items:\n        if isinstance(x, list):\n            result.extend(flatten_deep(x))\n        else:\n            result.append(x)\n    return result\n')
put('w6d4t10','import math\n\ndef circle(r):\n    return [round(math.pi * r ** 2, 2), round(2 * math.pi * r, 2)]\n')
put('w6d4t11','import random\n\ndef dice_rolls(seed, n):\n    random.seed(seed)\n    rolls = [random.randint(1, 6) for _ in range(n)]\n    return [rolls, sum(rolls), rolls.count(6)]\n')

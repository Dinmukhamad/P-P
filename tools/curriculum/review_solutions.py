"""Small reference implementations for deliberate spaced retrieval."""
REVIEW = {
'grade': '''def grade(score):
    if not 0<=score<=100: return None
    return 'A' if score>=90 else 'B' if score>=75 else 'C' if score>=60 else 'F'
''',
'max3': 'def max3(a,b,c):\n    best=a\n    if b>best: best=b\n    if c>best: best=c\n    return best\n',
'sign_product': 'def sign_product(nums):\n    sign=1\n    for n in nums:\n        if n==0: return 0\n        if n<0: sign=-sign\n    return sign\n',
'is_leap': 'def is_leap(year):\n    return year%400==0 or year%4==0 and year%100!=0\n',
'even_digit_count': 'def even_digit_count(nums):\n    return sum(len(str(n))%2==0 for n in nums)\n',
'is_prime': 'def is_prime(n):\n    if n<2: return False\n    d=2\n    while d*d<=n:\n        if n%d==0: return False\n        d+=1\n    return True\n',
'running_sum': 'def running_sum(nums):\n    result=[]; total=0\n    for x in nums:\n        total+=x; result.append(total)\n    return result\n',
'double_list': 'def double_list(nums):\n    return nums+nums\n',
'richest': 'def richest(accounts):\n    return max((sum(row) for row in accounts),default=0)\n',
'has_duplicates': 'def has_duplicates(nums):\n    seen=[]\n    for x in nums:\n        if x in seen: return True\n        seen.append(x)\n    return False\n',
'missing_number': 'def missing_number(nums):\n    n=len(nums)\n    return n*(n+1)//2-sum(nums)\n',
'evens': 'def evens(nums):\n    return [n for n in nums if n%2==0]\n',
'top3': 'def top3(nums):\n    return sorted(nums,reverse=True)[:3]\n',
'median': 'def median(nums):\n    if not nums: return None\n    a=sorted(nums); n=len(a)\n    return a[n//2] if n%2 else (a[n//2-1]+a[n//2])/2\n',
'sorted_squares': 'def sorted_squares(nums):\n    return sorted(n*n for n in nums)\n',
'digit_sum': 'def digit_sum(n):\n    n=abs(n); total=0\n    while n:\n        total+=n%10; n//=10\n    return total\n',
'sum_squares': 'def sum_squares(n):\n    return sum(i*i for i in range(1,n+1))\n',
'sum_even': 'def sum_even(nums):\n    return sum(x for x in nums if x%2==0)\n',
'is_palindrome_number': 'def is_palindrome_number(n):\n    return n>=0 and str(n)==str(n)[::-1]\n',
'fizzbuzz': 'def fizzbuzz(n):\n    return ["FizzBuzz" if i%15==0 else "Fizz" if i%3==0 else "Buzz" if i%5==0 else str(i) for i in range(1,n+1)]\n',
'plus_one': 'def plus_one(digits):\n    result=digits[:]; i=len(result)-1\n    while i>=0 and result[i]==9:\n        result[i]=0; i-=1\n    if i<0: return [1]+result\n    result[i]+=1\n    return result\n',
'valid_brackets': 'def valid_brackets(s):\n    stack=[]\n    for c in s:\n        if c in "([{": stack.append(c)\n        elif not stack or "([{\""[:3].index(stack.pop()) != ")] }".replace(" ","").index(c): return False\n    return not stack\n',
'max_profit': 'def max_profit(prices):\n    best=0; low=None\n    for price in prices:\n        low=price if low is None else min(low,price)\n        best=max(best,price-low)\n    return best\n',
'max_profit_many': 'def max_profit_many(prices):\n    return sum(max(0,b-a) for a,b in zip(prices,prices[1:]))\n',
'common_prefix': 'def common_prefix(words):\n    if not words: return ""\n    prefix=words[0]\n    for word in words[1:]:\n        while not word.startswith(prefix): prefix=prefix[:-1]\n    return prefix\n',
'first_palindrome': 'def first_palindrome(words):\n    return next((w for w in words if w==w[::-1]),"")\n',
'merge_intervals': 'def merge_intervals(intervals):\n    result=[]\n    for start,end in sorted(intervals):\n        if result and start<=result[-1][1]: result[-1][1]=max(result[-1][1],end)\n        else: result.append([start,end])\n    return result\n',
'three_sum': 'def three_sum(nums):\n    a=sorted(nums); result=[]\n    for i in range(len(a)-2):\n        if i and a[i]==a[i-1]: continue\n        lo=i+1; hi=len(a)-1\n        while lo<hi:\n            s=a[i]+a[lo]+a[hi]\n            if s<0: lo+=1\n            elif s>0: hi-=1\n            else:\n                result.append([a[i],a[lo],a[hi]]); lo+=1; hi-=1\n                while lo<hi and a[lo]==a[lo-1]: lo+=1\n                while lo<hi and a[hi]==a[hi+1]: hi-=1\n    return result\n',
'trap': 'def trap(height):\n    lo=0; hi=len(height)-1; left=right=total=0\n    while lo<=hi:\n        if left<=right:\n            left=max(left,height[lo]); total+=left-height[lo]; lo+=1\n        else:\n            right=max(right,height[hi]); total+=right-height[hi]; hi-=1\n    return total\n',
'spiral': 'def spiral(matrix):\n    a=[row[:] for row in matrix]; result=[]\n    while a:\n        result.extend(a.pop(0))\n        if a and a[0]: a=[list(row) for row in zip(*a)][::-1]\n    return result\n',
'rotate_matrix': 'def rotate_matrix(matrix):\n    result=[list(row) for row in zip(*matrix[::-1])]\n    matrix[:]=result\n    return matrix\n',
'except_self': 'def except_self(nums):\n    result=[1]*len(nums); left=1\n    for i in range(len(nums)):\n        result[i]=left; left*=nums[i]\n    right=1\n    for i in range(len(nums)-1,-1,-1):\n        result[i]*=right; right*=nums[i]\n    return result\n',
'search_range': 'def search_range(nums,target):\n    indices=[i for i,x in enumerate(nums) if x==target]\n    return [indices[0],indices[-1]] if indices else [-1,-1]\n',
'valid_sudoku': 'def valid_sudoku(board):\n    groups=[]\n    groups.extend(board); groups.extend(zip(*board))\n    for r in range(0,9,3):\n        for c in range(0,9,3): groups.append([board[i][j] for i in range(r,r+3) for j in range(c,c+3)])\n    for group in groups:\n        values=[x for x in group if x!="."]\n        if any(values.count(x)>1 for x in values): return False\n    return True\n',
}
# Use a transparent stack implementation; this version needs no dictionaries.
REVIEW['valid_brackets']='''def valid_brackets(s):
    stack=[]
    for c in s:
        if c in '([{':
            stack.append(c)
        else:
            if not stack: return False
            opening=stack.pop()
            if '([{'.index(opening) != ')]}'.index(c): return False
    return not stack
'''

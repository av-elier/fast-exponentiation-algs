
#include <stdio.h>
#include <locale>
#include <time.h>
#include "algorithms/Ilona/Browerfs.h"
#include "ExpAlgInterfaces.h"
using namespace std;
using namespace Ilona;

//NTL_CLIENT


BrowerSigned::BrowerSigned()
{
    setAuthor(L"Ilona Vinnichuk");
    setMethod(L"BrowerSigned");

	k = 0;
}

BrowerSigned::~BrowerSigned()
{
	vecx.clear();
	bin.clear();
	binN.clear();
}




 
/*------- auxiliary functions -------*/
 ZZ_p BrowerSigned::sum(ZZ_p a , ZZ_p b)
//сумма двух элементов конечного поля F_p
	{return a+b;}

 ZZ_p BrowerSigned::product(ZZ_p a , ZZ_p b)
//произведение двух элементов конечного поля F_p
	{return a*b;}

 ZZ_p BrowerSigned::square(ZZ_p a)
//возведение в квадрат элемента а из конечного поля F_p
	{return sqr(a);}
/*------- auxiliary functions have ended-------*/


ZZ BrowerSigned::findInvr(const ZZ& a)//возвращает x уравнения ax = 1 (mod p)
    {
		ZZ p = ZZ_p::modulus();
		ZZ r = a % p;
		if (IsZero(r))
			return conv<ZZ>(0);
		return rep(inv(conv<ZZ_p>(r)));
    }




/*------- precomputations auxilary functions  -------*/
long long BrowerSigned::pow2( unsigned long long P)
//2^P
{
	long long r ;
	r = 1;
		for (; P-- > 0;)
			r *= 2;
	return r;
}

//int k;
 long long BrowerSigned::kcount( ZZ n , int limit , int &degree )
//log_2(n)<= ( k*(k+1)*2^(2*k) )/( 2^{k+1}-k-2 )
//either k found as a result of inequality solving, or set as limit
//degree = 2^k-1
{
	if (IsZero(n))
	{
		degree = 1;
		return 1;
	}
	if (limit < 1)
		limit = 1;
	if (limit > 10)
		limit = 10;

	bool flag = false;
	int curK = 1;
	double logarifm2n = log(n) / log(2.0);
	while ((curK <= limit) && (!flag))
	{
		double twoToK = (double)pow2(curK);
		double twoTo2K = twoToK * twoToK;
		double rhs = ((double)curK * (curK + 1) * twoTo2K) / (twoToK * 2.0 - curK - 2.0);
		if (logarifm2n <= rhs)
			flag = true;
		else
			curK++;
	}

	if (!flag)
		curK = limit;
	degree = (int)(pow2(curK) - 1);
	return curK;
}

void BrowerSigned::dec_base( ZZ n, int base , vector<ZZ> &bin  )
//represents decimal number n in base=2k nubmber system(notation)
//lowest degree is located in the very first element of bin
//the highest in the last respectievely
{
	while( n >=1 )
	{
		bin.push_back( conv<ZZ>(n % base) );
	
		n = n/base;
	}
}


/*------- precomputations auxilary functions have ended -------*/


 void BrowerSigned::CreateNAF(ZZ x)
{
	long long sz = NumBits(x);
	long long size = sz + 1;

	ZZ c[2];
	c[0] = 0;
	ZZ n[2];
	n[0] = bit(x,0);

	for (long long i = 0; i < size; i++)
	{
		n[1] = bit(x, i + 1);
		c[1] = (c[0] + n[0] + n[1]) / 2;
		bin.push_back( c[0] + n[0] - 2 * c[1] );
		c[0] = c[1];
		n[0] = n[1];
	}
} 


 void BrowerSigned::InvNAF(ZZ n )
{
	long long l = bin.size();
	if (k < 1)
		k = 1;
	long long z = l / k;
	for (long long i = 0; i < z; i++)
	{
		ZZ val = conv<ZZ>(0);
		for (long long j = 0; j < k; j++)
		{
			val += bin[i * k + j] * pow2(j);
		}
		binN.push_back(val);
	}

	if (l % k > 0)
	{
		long long j = z * k;
		long long i = 0;
		ZZ val = conv<ZZ>(0);
		while (j < l)
		{
			val += bin[j] * pow2(i);
			j++;
			i++;
		}
		binN.push_back(val);
	}
} 

 void BrowerSigned::sigma( ZZ m , int k , int & s , ZZ & u )
//sigma(0) = (k,0)
//sigma(m) = (s,u), where m = u*2^s
{
	if ( IsZero(m) )
	{
		s = k ;
		u = 0 ;
	}
	else
	{
		s = 0;
		u = m;
		while ( !IsOdd(u) )
		{
			u = u / 2 ;
			s++;
		}
	}
}

/*------- method auxilary functions have ended -------*/

/*------- method auxilary functions  -------*/
 void BrowerSigned::precalculate(  ZZ_p x,ZZ exponent )
//degree = 2^k-1
// vecx = [ 1,x^1,x^(-1),x^3,x^(-3), x^5, ... , x^degree, x^(-degree) ]
{
	vecx.clear();
	bin.clear();
	binN.clear();

    int degree = 1;
	k = (int)kcount( exponent , 10 , degree );
	CreateNAF(exponent);
	InvNAF(exponent);

	ZZ_p xInv = inv(x);
	ZZ_p sq_x = square(x);
	ZZ_p sq_x_inv = square(xInv);

	vecx[conv<ZZ>(0)] = 1;
	vecx[conv<ZZ>(1)] = x;
	vecx[conv<ZZ>(-1)] = xInv;

	if ( degree >= 3 )
	{
		vecx[conv<ZZ>(3)] = product( x , sq_x );
		vecx[conv<ZZ>(-3)] = product( xInv , sq_x_inv );

		for ( int i = 5 ; i <= degree ; i += 2 )
		{
			vecx[conv<ZZ>(i)] = product( sq_x , vecx[conv<ZZ>(i - 2)] );
			vecx[conv<ZZ>(-i)] = product( sq_x_inv , vecx[conv<ZZ>(-(i - 2))] );
		}
	}
}





/*------- Brower's method -------*/
 ZZ_p BrowerSigned::exp( ZZ_p x , ZZ exponent )
//the method that should be assessed/measured !!!!!!!!
//it's called in brower_with_precomps  or anything like that
{	
	if (IsZero(exponent))
		return conv<ZZ_p>(1);
	if (IsZero(x))
		return conv<ZZ_p>(0);

	precalculate(x, exponent);
	ZZ_p y = conv<ZZ_p>(1);
	int i,j,s;
	ZZ u;
	ZZ ni;

	for ( i = (int)binN.size()-1 ; i >= 0 ; i--)
	{
		ni = binN[i];
		sigma(ni,k,s,u);
		
		for ( j = 1 ; j <= k-s ; j++ )
			sqr(y, y);

		y = product( y , vecx[u] );
		
		for ( j = 1 ; j <= s ; j++ )
			sqr(y, y);
	}
	vecx.clear();
	binN.clear();
	bin.clear();
	return y;
}    

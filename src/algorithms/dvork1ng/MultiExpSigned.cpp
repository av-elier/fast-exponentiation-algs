#include "algorithms/dvork1ng/MultiExpSigned.h"

namespace dvork1ng
{
	MultiExpSigned::MultiExpSigned()
	{
		setAuthor(L"dvork1ng");
		setMethod(L"MultiExpSigned");
	}

	MultiExpSigned::~MultiExpSigned()
	{
	}

	ZZ MultiExpSigned::ExpandMinExp(ZZ lessExp, ZZ bigExp)
	{
		return lessExp;
	}

	void MultiExpSigned::precalculate(ZZ_p x, ZZ_p x1)
	{
		x_ = IsZero(x) ? conv<ZZ_p>(1) : inv(x);
		x1_ = IsZero(x1) ? conv<ZZ_p>(1) : inv(x1);
		xx1 = x * x1;
		x_x1 = x_ * x1;
		xx1_ = x * x1_;
		x_x1_ = x_ * x1_;
	}

	NAF MultiExpSigned::ConvertToNAF(ZZ exp)
	{
		NAF result;
		result.exp = 0;
		result.service = 0;
		if (IsZero(exp))
			return result;

		long size = NumBits(exp) + 1;
		int c0 = 0;
		int n0 = bit(exp, 0);
		for (long i = 0; i < size; ++i)
		{
			int n1 = bit(exp, i + 1);
			int c1 = (c0 + n0 + n1) / 2;
			int digit = c0 + n0 - 2 * c1;
			if (digit == 1)
			{
				SetBit(result.exp, i);
			}
			else if (digit == -1)
			{
				SetBit(result.exp, i);
				SetBit(result.service, i);
			}
			c0 = c1;
			n0 = n1;
		}
		return result;
	}

	ZZ_p MultiExpSigned::exp(ZZ_p x, ZZ exp, ZZ_p x1, ZZ exp1)
	{
		if (IsZero(exp) && IsZero(exp1))
			return conv<ZZ_p>(1);
		if ((IsZero(x) && !IsZero(exp)) || (IsZero(x1) && !IsZero(exp1)))
			return conv<ZZ_p>(0);

		precalculate(x, x1);
		ZZ_p result = conv<ZZ_p>(1);

		NAF expNAF = ConvertToNAF(exp);
		NAF exp1NAF = ConvertToNAF(exp1);

		int l = NumBits(expNAF.exp) > NumBits(exp1NAF.exp) ? NumBits(expNAF.exp) : NumBits(exp1NAF.exp);

		for (int i = l - 1; i >= 0; --i)
		{
			sqr(result, result);
			if ((bit(expNAF.exp, i) == 1 && bit(expNAF.service, i) == 0) &&
				(bit(exp1NAF.exp, i) == 1 && bit(exp1NAF.service, i) == 0))    //x = 1, x1 = 1
			{
				result *= xx1;
			}
			else if ((bit(expNAF.exp, i) == 1 && bit(expNAF.service, i) == 1) &&  //x = -1, x1 = 1
				(bit(exp1NAF.exp, i) == 1 && bit(exp1NAF.service, i) == 0))
			{
				result *= x_x1;
			}
			else if ((bit(expNAF.exp, i) == 1 && bit(expNAF.service, i) == 0) &&  //x = 1, x1 = -1
				(bit(exp1NAF.exp, i) == 1 && bit(exp1NAF.service, i) == 1))
			{
				result *= xx1_;
			}
			else if ((bit(expNAF.exp, i) == 1 && bit(expNAF.service, i) == 1) &&  //x = -1, x1 = -1
				(bit(exp1NAF.exp, i) == 1 && bit(exp1NAF.service, i) == 1))
			{
				result *= x_x1_;
			}
			else if ((bit(expNAF.exp, i) == 0) &&                               //x = 0, x1 = 1
				(bit(exp1NAF.exp, i) == 1 && bit(exp1NAF.service, i) == 0))
			{
				result *= x1;
			}
			else if ((bit(expNAF.exp, i) == 0) &&                              //x = 0, x1 = -1
				(bit(exp1NAF.exp, i) == 1 && bit(exp1NAF.service, i) == 1))
			{
				result *= x1_;
			}
			else if ((bit(expNAF.exp, i) == 1 && bit(expNAF.service, i) == 0) &&   //x = 1, x1 = 0
				(bit(exp1NAF.exp, i) == 0))
			{
				result *= x;
			}
			else if ((bit(expNAF.exp, i) == 1 && bit(expNAF.service, i) == 1) &&  //x = -1, x1 = 0
				(bit(exp1NAF.exp, i) == 0))
			{
				result *= x_;
			}
		}
		return result;
	}
} /* namespace dvork1ng */

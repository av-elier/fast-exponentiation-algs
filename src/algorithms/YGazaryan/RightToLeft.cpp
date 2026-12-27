#include "algorithms/YGazaryan/RightToLeft.h"

namespace YGazaryan {

RightToLeft::RightToLeft(){
		setAuthor(L"YGazaryan");
		setMethod(L"RightToLeft");
}
RightToLeft::~RightToLeft(){
    bin.clear();
}
void RightToLeft::CreateNAF(ZZ x)
{
	if (IsZero(x))
		return;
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
ZZ RightToLeft::findInvr(const ZZ& a)
{
	ZZ p = ZZ_p::modulus();
	ZZ r = a % p;
	if (IsZero(r))
		return conv<ZZ>(0);
	return rep(inv(conv<ZZ_p>(r)));
}
ZZ_p RightToLeft::exp(ZZ_p x, ZZ exponent){
	if (IsZero(exponent))
		return conv<ZZ_p>(1);
	if (IsZero(x))
		return conv<ZZ_p>(0);

	bin.clear();

	ZZ_p y = conv<ZZ_p>(1);
	ZZ_p xInv = inv(x);

	CreateNAF(exponent);
	int l = (int)bin.size() - 1;

	for (int i = 0; i <= l; ++i) {
		if (bin[i] == 1)
			y *= x;
		else if (bin[i] == -1)
			y *= xInv;

		if (i < l) {
			sqr(x, x);
			sqr(xInv, xInv);
		}
	}
	bin.clear();
	return y;
}

}

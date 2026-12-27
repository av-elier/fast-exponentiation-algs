#include "algorithms/Popova/ShamirUnsigned.h"

using namespace Popova;
using namespace std;

ShamirUnsigned::ShamirUnsigned()
{
    setAuthor(L"Svetlana Popova");
    setMethod(L"ShamirUnsigned");
	gsize = 0;
	r = 0;
}

ShamirUnsigned::~ShamirUnsigned()
{
}

void ShamirUnsigned::precalculate(ZZ_p x, ZZ exponent)
{
	long bits = NumBits(exponent);
	long targetParts = bits >= 4 ? 4 : 1;
	long chunkBits = (bits + targetParts - 1) / targetParts;
	if (chunkBits < 1)
		chunkBits = 1;
	ZZ base = conv<ZZ>(1) << chunkBits;

	r = FromDecToAny(exponent, base);
	gseqCalc(x, base, r);
}

long ShamirUnsigned::getLen(long size)
{
	long len = 0;
	for (long i = 0; i < size; i++)
	{
		long templ = IsZero(nseq[i]) ? 0 : NumBits(nseq[i]);
		if (templ > len)
			len = templ;
	}
	return len;
}

void ShamirUnsigned::xseqCalc(ZZ_p x, ZZ base, long size)
{
	xseq.assign(size, conv<ZZ_p>(1));
	if (size <= 0)
		return;
	xseq[0] = x;

	for (long i = 1; i < size; i++)
		xseq[i] = xInDegBase(xseq[i - 1], base);
}

void ShamirUnsigned::gseqCalc(ZZ_p x, ZZ base, long size)
{
	xseqCalc(x, base, size);

	gsize = 1L << size;
	gseq.assign(gsize, conv<ZZ_p>(1));

	for (long i = 0; i < gsize; i++)
	{
		ZZ_p val = conv<ZZ_p>(1);
		for (long j = 0; j < size; j++)
		{
			if ((i >> j) & 1L)
				val *= xseq[j];
		}
		gseq[i] = val;
	}
}

ZZ_p ShamirUnsigned::xInDegBase(ZZ_p x, ZZ base)
{
	ZZ_p y = conv<ZZ_p>(1);
	int l = NumBits(base);

	for (int i = 0; i < l; ++i)
	{
		if (bit(base, i) == 1)
			y *= x;
		if (i + 1 < l)
			sqr(x, x);
	}

	return y;
}

ZZ_p ShamirUnsigned::exp(ZZ_p x, ZZ exponent)
{
	if (IsZero(exponent))
		return conv<ZZ_p>(1);
	if (IsZero(x))
		return conv<ZZ_p>(0);

	precalculate(x, exponent);

	long l = getLen(r);
	ZZ_p y = conv<ZZ_p>(1);

	for (long k = l - 1; k >= 0; k--)
	{
		sqr(y, y);

		long i = 0;
		for (long j = 0; j < r; j++)
		{
			if (bit(nseq[r - 1 - j], k))
				i |= (1L << j);
		}

		if (i != 0)
			y *= gseq[i];
	}

	return y;
}

long ShamirUnsigned::FromDecToAny(ZZ exponent, ZZ base)
{
	ZZ newExp = exponent;
	long r_ = 1;

	if (newExp < base)
	{
		nseq.assign(1, newExp);
	}
	else
	{
		while (newExp >= base)
		{
			r_++;
			newExp = newExp / base;
		}

		nseqCalc(exponent, base, r_);
	}

	return r_;
}

void ShamirUnsigned::VectInvert(const std::vector<ZZ>& v)
{
	nseq.resize(v.size());
	for (size_t i = 0; i < v.size(); i++)
		nseq[i] = v[v.size() - 1 - i];
}

void ShamirUnsigned::nseqCalc(ZZ exponent, ZZ base, long r_)
{
	std::vector<ZZ> tempn(r_);
	ZZ newExp = exponent;

	for (long i = 0; i < r_; i++)
	{
		tempn[i] = newExp % base;
		newExp = newExp / base;
	}

	VectInvert(tempn);
}


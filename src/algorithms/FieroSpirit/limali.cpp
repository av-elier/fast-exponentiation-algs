/*
 * limali.cpp
 *
 *  Created on: 27 ���. 2013 �.
 *      Author: FieroSpirit
 */

#include "algorithms/fierospirit/limali.h"
//#include "limali.h"	q


namespace FieroSpirit {

limali::limali()
	: h(0), a(0), v(0), r(0), l(0)
{
	setAuthor(L"FieroSpirit");
	setMethod(L"LimaLi");
}

limali::~limali() 
//the destructor. It is only one, u know
{
	G.clear();
}

inline int limali::pow2( unsigned int P)
//2^P
{
	return 1<<P;
}

void limali::precalc(ZZ_p x)
{
	this->x = x;
	p = ZZ_p::modulus();
	l = NumBits(p);
	if (l < 1)
		l = 1;

	if (l >= 256) {
		h = 6;
		v = 4;
	} else if (l >= 32) {
		h = 4;
		v = 2;
	} else if (l >= 4) {
		h = 2;
		v = 2;
	} else {
		h = 1;
		v = 1;
	}

	r = (l + h * v - 1) / (h * v);
	a = v * r;
	G.clear();
	gcomputing(x);
}

void limali::gcomputing(ZZ_p x)
//filling the table with computed values of G[j][i], where
//j in [0,v-1] ; i in [0, 2^h - 1]
{
	vector< vector<ZZ_p> > bases(h, vector<ZZ_p>(v));
	ZZ_p cur = x;
	for (int s = 0; s < h; ++s) {
		for (int j = 0; j < v; ++j) {
			bases[s][j] = cur;
			for (int t = 0; t < r; ++t) {
				sqr(cur, cur);
			}
		}
	}
	x_top = cur;

	int tableSize = pow2(h);
	G.assign(v, vector<ZZ_p>(tableSize, conv<ZZ_p>(1)));
	for (int j = 0; j < v; ++j) {
		for (int i = 1; i < tableSize; ++i) {
			int s = 0;
			while (((i >> s) & 1) == 0)
				++s;
			int prev = i ^ pow2(s);
			if (prev == 0)
				G[j][i] = bases[s][j];
			else
				G[j][i] = product(G[j][prev], bases[s][j]);
		}
	}
}

ZZ_p limali::exp(ZZ n)
{
	if (IsZero(n))
		return conv<ZZ_p>(1);

	ZZ_p y = conv<ZZ_p>(1);
	long nBits = NumBits(n);

	for (int k = r - 1; k >= 0; --k) {
		y = square(y);
		for (int j = v - 1; j >= 0; --j) {
			int i = 0;
			for (int s = 0; s < h; ++s) {
				long index = (long)a * s + (long)j * r + k;
				if (index < nBits && bit(n, index) != 0) {
					i |= pow2(s);
				}
			}
			if (i != 0)
				y = product(y, G[j][i]);
		}
	}

	// Handle exponents wider than the precomputed comb span (h * a bits)
	long span = (long)h * a;
	if (nBits > span) {
		ZZ_p high = conv<ZZ_p>(1);
		ZZ_p cur = x_top;
		for (long idx = span; idx < nBits; ++idx) {
			if (bit(n, idx) != 0)
				high = product(high, cur);
			if (idx + 1 < nBits)
				sqr(cur, cur);
		}
		y = product(y, high);
	}

	return y;
}

} /* namespace FieroSpirit */

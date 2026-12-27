/*
 * Euclid.cpp
 *
 *  Created on: 21 нояб. 2013 г.
 *      Author: Adelier
 */

#include "algorithms/adelier/Euclid.h"

NTL_CLIENT

namespace Adelier {

Euclid::Euclid(int _radixBitCount, ExpAlg *_simpleAlg)
	: simpleAlg(_simpleAlg), radixBitCount(1), length(0) {
	setAuthor(L"Adelier");
	setMethod(L"Euclid");

	setRadixBitCountAndMask(_radixBitCount);
}
void Euclid::setRadixBitCountAndMask(int _radixBitCount) {
	radixBitCount = _radixBitCount < 1 ? 1 : _radixBitCount;
	mask = (conv<ZZ>(1) << radixBitCount) - 1;
}

Euclid::~Euclid() {
}


void Euclid::precalc(ZZ_p x){
	long bits = NumBits(ZZ_p::modulus());
	if (bits < 1)
		bits = 1;
	length = (int)((bits - 1) / radixBitCount + 1);
	xdegs.assign(length, conv<ZZ_p>(1));

	ZZ_p y = x;
	xdegs[0] = y;
	for (int i = 1; i < length; i++) {
		for (int j = 0; j < radixBitCount; j++)
			sqr(y, y);
		xdegs[i] = y;
	}
}

ZZ_p Euclid::exp(ZZ n){
	if (IsZero(n) || xdegs.empty())
		return conv<ZZ_p>(1);

	std::vector<ZZ> ndegs = toRadixRepresentation(n);
	std::vector<ZZ_p> localXdegs = xdegs;
	while (localXdegs.size() < ndegs.size()) {
		ZZ_p y = localXdegs.back();
		for (int j = 0; j < radixBitCount; ++j)
			sqr(y, y);
		localXdegs.push_back(y);
	}
	int curLength = (int)localXdegs.size();

	if (curLength <= 1)
		/*
		 * Слишком короткое число для этого метода, вызовется просто
		 * алгоритм для "коротких" чисел {@code simpleAlg}
		 */
		return simpleAlg->exp(localXdegs[0], n);

	while (true) {
		// найти индексы для двух максимальных 1-самый, 2-второй
		// k1
		int k1 = 0;
		for (int i = 1; i < curLength; i++) {
			if (ndegs[i] > ndegs[k1]) {
				k1 = i;
			}
		}
		// k2
		int k2 = k1 == 0 ? 1 : 0;
		for (int i = 0; i < curLength; i++) {
			if (i != k1 && ndegs[i] > ndegs[k2]) {
				k2 = i;
			}
		}

		// если второй == 0 - return x_M^nm
		if (ndegs[k2] == 0)
			return simpleAlg->exp(localXdegs[k1], ndegs[k1]);
		// иначе
		// d = n_M / n_N
		ZZ d = ndegs[k1] / ndegs[k2];
		// x_N = x_M^d * x_N
		localXdegs[k2] = localXdegs[k2] * simpleAlg->exp(localXdegs[k1], d);
		// n_M = n_M mod n_N
		ndegs[k1] = ndegs[k1] % ndegs[k2];
	}
}
std::vector<ZZ> Euclid::toRadixRepresentation(ZZ val) const {
	std::vector<ZZ> radixRepr;
	while (val > 0) {
		radixRepr.push_back(val & mask);
		val >>= radixBitCount;
	}
	if ((int)radixRepr.size() < length)
		radixRepr.resize(length, conv<ZZ>(0));
	return radixRepr;
}

} /* namespace Adelier */

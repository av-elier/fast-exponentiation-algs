#include "algorithms/Ilona/Montgomeri.h"

namespace Ilona {

Montgomeri::Montgomeri() {
	setAuthor(L"Ilona");
	setMethod(L"Montgomeri");
}
Montgomeri::~Montgomeri() {
}
ZZ_p Montgomeri::exp(ZZ_p x, ZZ exponent) {
	if (IsZero(exponent))
		return conv<ZZ_p>(1);

	ZZ_p y = x;
	ZZ_p z = sqr(x);

	int l = NumBits(exponent);

	for (int i = l - 2; i >= 0; --i) {
		if (bit(exponent, i) == 1) {
			y *= z;
			sqr(z, z);
		} else {
			z *= y;
			sqr(y, y);
		}
	}
	return y;
}

} /* namespace Adelier */

#include "algorithms/kamenevs/KuniHero.h"
#include <algorithm>

Kunihero::Kunihero(int k) : k(k)
{
	setAuthor(L"Kamenevs");
	setMethod(L"Kunihiro");
}

vector<string>* Kunihero::create_str_dicitionary(string s)
{
	if (s.empty())
		return new vector<string>();

	double p = 0;
	for (size_t i = 0; i < s.length(); ++i)
		p+=s[i] - 48;
	p /= s.length();

	Node* n = fill(k,p);
	
	vector<string>* res = (n->get_paths());
	delete n;
	
	for (size_t i = 0; i < res->size(); ++i)
	{
		size_t lastOne = (*res)[i].find_last_of("1");
		if (lastOne != string::npos)
			(*res)[i] = (*res)[i].substr(0, lastOne + 1);
	}
	return res;
}
vector<ZZ>* Kunihero::create_num_dicitionary(vector<string>& strs)
{
	vector<ZZ>* res = new vector<ZZ>();
		for (int i = 0; i < strs.size(); ++i)
		{
			ZZ z;
			conv(z,0);
			for (int j = 0; j < strs[i].size(); ++j)
			{
				if (strs[i][j]=='1')
				{
					SetBit(z,strs[i].size() - j - 1);
				}
			}
			res->push_back(z);
		}
		return res;
}

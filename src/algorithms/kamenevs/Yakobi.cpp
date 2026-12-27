#include "algorithms/kamenevs/Yakobi.h"
#include <algorithm>

Yakobi::Yakobi()
{
	setAuthor(L"Kamenevs");
	setMethod(L"Yakobi");
}

vector<string>* Yakobi::create_str_dicitionary(string s)
{
	vector<string>* res = new vector<string>();
	if (s.empty())
		return res;

	reverse(s.begin(),s.end());
	size_t i = 0;
	vector<string>* strs = new vector<string>();
	string tmp = "";
	while (i<s.length())
	{
		tmp.insert(0,1,s[i++]);
		bool contains = false;
		for (size_t j = 0; j < strs->size(); ++j)
			if (!(*strs)[j].compare(tmp))
			{
				contains = true;
				break;
			}
		if (!contains)
		{
				strs->push_back(tmp);
				tmp.clear();
		}
	}
	for (size_t idx = 0; idx < strs->size();++idx)
	{
		size_t lastOne = (*strs)[idx].find_last_of("1");
		if (lastOne == string::npos)
			continue;
		string part = (*strs)[idx].substr(0, lastOne + 1);
		size_t firstOne = part.find_first_of("1");
		if (firstOne == string::npos)
			continue;
		part = part.substr(firstOne);
		bool contains = false;
		for (size_t j = 0; j < res->size();++j)
		{
			if (!(*res)[j].compare(part))
			{
				contains = true;
				break;
			}
		}
		if (!contains)
			res->push_back(part);
	}
	delete strs;
	return res;
}
vector<ZZ>* Yakobi::create_num_dicitionary(vector<string>& strs)
{
	vector<ZZ>* dictionary = new vector<ZZ>();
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
		dictionary->push_back(z);
	}
	return dictionary;
}

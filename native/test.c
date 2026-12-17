#include "locate.h"
#include <assert.h>

int main(void) {
    assert(first_match("abc",3,"a",1)==0);
    assert(first_match("abc",3,"bc",2)==1);
    assert(first_match("aaa",3,"aa",2)==0);
    assert(first_match("a",1,"ab",2)==1);
    assert(first_match("a\0b",3,"b",1)==2);
    assert(first_match("abc",3,"",0)==3);
    assert(first_match("abc",3,"d",1)==3);
}

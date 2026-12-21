@interface Greeter
- (int)greet:(int)x;
@end
@implementation Greeter
- (int)greet:(int)x { return x + 1; }
@end
int use(void) { Greeter *g = 0; return [g greet:4]; }

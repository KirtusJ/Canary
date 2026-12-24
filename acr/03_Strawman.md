# Strawman

These sentences sound like Canary and are wrong. Each one is refuted here so that nobody has to do it later, and none of them may be used to praise or to attack it.

| Louder than the evidence | What is true |
|---|---|
| "Canary programs have no bugs" | They cannot touch what they were not given. A function of the standard library compared 17 to 31 bytes and forgot the ones in the middle. It was accepted, rightly, and wrong |
| "Canary is faster than C" | The functions of its library are mostly faster than *plain loops* in C. The machine code comes from C compilers, so nothing here is faster than C can be. Six of 37 are slower, among them moving and comparing memory, where the C library has better code for this processor |
| "It is safer than Rust" | It is another kind of safety. Rust says something about whole programs with ownership, threads and libraries, and has a door called `unsafe`. Canary says something about single functions, has no door, and knows nothing of a program around them. The caller in C can break a contract without anybody noticing |
| "It is proven" | The main rules are proven for a small processor. The Rust program, the readers of instructions and the loader are tested, not proven |
| "The AI finds the proofs" | The built-in scout finds them, without a model. A model can add hints, and adopt functions through the tool server. That this helps with hard functions was not measured |
| "It accepts any C code" | Of 44 functions written before the checker existed it accepts 43 from gcc and 40 from clang. They are the kind of function it is for: loops over arrays with an index. Lists with pointers, recursion, function pointers, and products of two unknown numbers as an index are refused |
| "It replaces a sandbox" | It needs none for what it accepts, and offers nothing for the rest. There is no system call in it, so somebody else has to do what needs one |
| "Threads are safe" | Shared memory cannot be torn, and nothing is touched that was not given. Whether an algorithm with threads does what it should is not looked at |
| "It has no dependencies" | The checker has none. The standard library was written in C and compiled with gcc and clang, whom nobody has to trust, but who were needed |

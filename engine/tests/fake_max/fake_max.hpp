// Test-side view of the fake Max kernel (see fake_max.cpp).
#pragma once
#include "ext.h"
#include "z_dsp.h"

#include <string>
#include <vector>

namespace fakemax
{
using Perform64 = void (*)(void*, t_object*, double**, long, double**, long, long, long, void*);
struct Outlet
{
    void* owner;
    std::string type;
    int creationIndex; // Max creates outlets right to left: the last created is outlet 0
};
struct Msg
{
    Outlet* outlet;
    std::string sel;
    std::vector<std::string> args;
};
struct Clock
{
    void* obj;
    method fn;
    bool armed;
    bool dead = false;
};
struct State
{
    void* cls = nullptr;
    int signalInlets = 0;
    std::vector<Outlet*> outlets;
    std::vector<Msg> messages;
    std::vector<Clock*> clocks;
    std::vector<std::string> console;
    method quitTask = nullptr;
    void* quitArg = nullptr;
    void* performObj = nullptr;
    Perform64 perform = nullptr;
    bool itmValid = true, itmPlaying = false;
    double itmTicks = 0, itmTempo = 120;
};
State& state();
void* newObject(const std::vector<t_atom>& args);
void freeObject(void* x);
void send(void* x, const std::string& sel, const std::vector<t_atom>& args);
void tickClocks();
method findMethod(const std::string& name);
void* newMatrix(const std::string& name, int w, int h);
const std::vector<uint8_t>& matrixData(void* m, int& w, int& h);
} // namespace fakemax

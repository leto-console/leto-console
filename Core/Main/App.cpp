/*
 * MainApp.cpp
 *
 *  Created on: Feb 11, 2025
 *      Author: Timur
 */

#ifndef USE_HAL_DRIVER

#include "Application/System.hpp"

#ifdef __EMSCRIPTEN__
#include <emscripten.h>
#include <LetoOS/System/SystemRestart.hpp>

static Application* WebApp = nullptr;

static void WebFrame()
{
	if (!WebApp)
	{
		emscripten_cancel_main_loop();
		return;
	}

	// Shedule() выполняет одну задачу за вызов, поэтому за кадр даём
	// планировщику несколько итераций — иначе задачи и отрисовка отстают.
	for (int i = 0; i < 24; ++i)
	{
		if (!WebApp->Loop())
		{
			const bool reboot = WebApp->GetRebootFlag();
			emscripten_cancel_main_loop();
			if (reboot)
			{
				SystemRestart();
				// SystemRestart() в LetoOS пока не перезагружает страницу — страхуемся.
				emscripten_run_script("window.location.reload()");
			}
			return;
		}
	}
}

int main(int argc, char* argv[])
{
	WebApp = new Application{ argc, argv };
	WebApp->Init();
	emscripten_set_main_loop(WebFrame, 0, true);
	return 0;
}
#else
int main(int argc, char* argv[])
{
	bool reboot = false;
	do
	{
		Application app{ argc, argv };
		app.Init();

		while (app.Loop())
		{
		}

		reboot = app.GetRebootFlag();
	} 
	while (reboot);
	return 0;
}
#endif

#endif

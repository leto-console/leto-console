/**
 * @file System.cpp
 * @date Dec 29, 2024
 * @author: Rakhimov T.
 */

#include "Application/System.hpp"

#include <LetoOS/LetoAPI_V1_System/Make.hpp>
#include <LetoOS/System/SystemSceneManager.hpp>
#include <LetoOS/Time/TimeUtils.hpp>

#include <cinttypes>
#include <Data/StaticText.hpp>

#ifdef _WIN32
#include <string>
#endif

Application* SysInstance = nullptr;

// ----------------------------------------------------------------------------------------------------
//  Платформозависимые включения и инициализации приложения (HAL, Win32, Linux)
// ----------------------------------------------------------------------------------------------------

#ifdef __STM32__

#include <LetoOS/HAL_include/HAL.hpp>

#include "main.h"

#else

#include <iostream>
#include <LetoOS/Utils/FileConfig.hpp>

#endif

// ------------------------------------- Инициализация HAL-версии -------------------------------------

#ifdef __STM32__

Application::Application(Periphery periphery) :
	hi2c{ periphery.hi2c },
	htim{ periphery.htim },
	huart_console{ periphery.huart_console },
	huart_web{ periphery.huart_web },
	hrtc{ periphery.hrtc },
	eeprom_24c_08{ hi2c, (256 / 8) * 1024 },
#if defined(USE_SSD1306)
	display{ hi2c, true }
#elif defined(USE_ST7735)
	display{ nullptr }
#endif
{
}

Application::~Application()
{
}
#endif

// -------------------------------------- Инициализация PC-версии -------------------------------------

#ifndef __STM32__

// #if defined(__WIN__)
// #include <windows.h>
// #endif

Application::Application(int argc, char** argv) :
	arg_parser{ argc, argv },
	eeprom_24c_08{ (256 / 8) * 1024, arg_parser.FindArg("--client") ? "client.eeprom" : "server.eeprom" },
#if defined(USE_SSD1306)
	display{ 128, 64, 3 }
#elif defined(USE_ST7735)
	display{ 160, 128, 3 }
#endif
{
}
Application::~Application()
{
}
#endif

// ----------------------------------------------------------------------------------------------------

#include <LetoOS/CommandHandler/CommandHandler.hpp>
#include <LetoOS/CommandHandler/ConsoleCommand.hpp>
#include <LetoOS/TaskHandler/PriorityTaskSheduler.hpp>
#include <LetoOS/GamesSupport/GameCenter.hpp>
#include <LetoOS/Graphics/IDisplayTasks.hpp>
#include <LetoOS/Input/UserInputTask.hpp>

class PrintCommand : public ConsoleCommand
{
public:
	PrintCommand(const StaticText32& name, const StaticText32& descr)
		: ConsoleCommand{ name, descr }
	{
	}
	void Handle(const StaticListView<StaticText32>& args) const override
	{
		if (args.size() == 1)
		{
			for (PriorityTask* task : PriorityTaskSheduler::GetList())
			{
				printf("[Task] %s - %f\n", task->GetName().ConstChar(), task->GetAverageDurationMs());
			}
			return;
		}
		else if (args.size() == 2)
		{
			printf("%s\n", args[1].ConstChar());
			return;
		}
		printf("Invalid args\n");
	}
};

// ----------------------------------------------------------------------------------------------------

#ifdef USE_HAL_DRIVER

#define GPIO_PIN_SCL GPIO_PIN_8
#define GPIO_PIN_SDA GPIO_PIN_9

void I2C_ResetBus(I2C_HandleTypeDef* hi2c)
{
	// Отключаем I2C
	HAL_I2C_DeInit(hi2c);

	// Переводим пины в GPIO режим
	GPIO_InitTypeDef GPIO_InitStruct = { 0 };
	GPIO_InitStruct.Pin = GPIO_PIN_SDA | GPIO_PIN_SCL; // укажите ваши пины
	GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_OD;
	GPIO_InitStruct.Pull = GPIO_NOPULL;
	GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
	HAL_GPIO_Init(GPIOB, &GPIO_InitStruct); // например, порт B

	// Генерируем 9+ импульсов CLK, чтобы "сбросить" slave
	for (int i = 0; i < 10; i++) {
		HAL_GPIO_WritePin(GPIOB, GPIO_PIN_SCL, GPIO_PIN_RESET);
		HAL_Delay(1); // !!!!! TODO: изменен SysTick
		HAL_GPIO_WritePin(GPIOB, GPIO_PIN_SCL, GPIO_PIN_SET);
		HAL_Delay(1); // !!!!! TODO: изменен SysTick
	}

	// Формируем STOP: SDA = 0 -> 1 при SCL = 1
	HAL_GPIO_WritePin(GPIOB, GPIO_PIN_SDA, GPIO_PIN_RESET);
	HAL_Delay(1); // !!!!! TODO: изменен SysTick
	HAL_GPIO_WritePin(GPIOB, GPIO_PIN_SCL, GPIO_PIN_SET);
	HAL_Delay(1); // !!!!! TODO: изменен SysTick
	HAL_GPIO_WritePin(GPIOB, GPIO_PIN_SDA, GPIO_PIN_SET);
	HAL_Delay(1); // !!!!! TODO: изменен SysTick

	// Возвращаем пины в I2C режим
	GPIO_InitStruct.Mode = GPIO_MODE_AF_OD;
	GPIO_InitStruct.Pull = GPIO_PULLUP;
	HAL_GPIO_Init(GPIOB, &GPIO_InitStruct);

	// Перезапускаем I2C
	HAL_I2C_Init(hi2c);
}

class I2CCom : public ConsoleCommand
{
protected:
	I2C_HandleTypeDef* hi2c;
public:
	I2CCom(const StaticText32& my_name, const StaticText32& descr, I2C_HandleTypeDef* hi2c)
		: ConsoleCommand{ my_name, descr }, hi2c{ hi2c }
	{
	}
	void Handle(const StaticListView<StaticText32>& args) const override
	{
		if (args.size() == 2)
		{
			if (args[1] == "restart")
			{
				I2C_ResetBus(hi2c);
				return;
			}
		}
		printf("Invalid args\n");
	}
};

#include <LetoOS/NRF24L01/nrf24l01.h>

void PrintNRFInfo(UART_HandleTypeDef* huart)
{
  char str[64] = {0,};

	uint8_t status = get_status();
	  snprintf(str, 64, "get_status: 0x%02x\n\r", status);
	  HAL_UART_Transmit(huart, (uint8_t*)str, strlen(str), 1000);

	  status = getPALevel();
	  snprintf(str, 64, "getPALevel: 0x%02x  ", status);
	  HAL_UART_Transmit(huart, (uint8_t*)str, strlen(str), 1000);

	  if(status == 0x00)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_PA_MIN\n\r", strlen("RF24_PA_MIN\n\r"), 1000);
	  }
	  else if(status == 0x01)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_PA_LOW\n\r", strlen("RF24_PA_LOW\n\r"), 1000);
	  }
	  else if(status == 0x02)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_PA_HIGH\n\r", strlen("RF24_PA_HIGH\n\r"), 1000);
	  }
	  else if(status == 0x03)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_PA_MAX\n\r", strlen("RF24_PA_MAX\n\r"), 1000);
	  }

	  status = getChannel();
	  snprintf(str, 64, "getChannel: 0x%02x № %d\n\r", status, status);
	  HAL_UART_Transmit(huart, (uint8_t*)str, strlen(str), 1000);

	  status = getDataRate();
	  snprintf(str, 64, "getDataRate: 0x%02x  ", status);
	  HAL_UART_Transmit(huart, (uint8_t*)str, strlen(str), 1000);

	  if(status == 0x02)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_250KBPS\n\r", strlen("RF24_250KBPS\n\r"), 1000);
	  }
	  else if(status == 0x01)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_2MBPS\n\r", strlen("RF24_2MBPS\n\r"), 1000);
	  }
	  else
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_1MBPS\n\r", strlen("RF24_1MBPS\n\r"), 1000);
	  }

	  status = getPayloadSize();
	  snprintf(str, 64, "getPayloadSize: %d\n\r", status);
	  HAL_UART_Transmit(huart, (uint8_t*)str, strlen(str), 1000);

	  status = getCRCLength();
	  snprintf(str, 64, "getCRCLength: 0x%02x  ", status);
	  HAL_UART_Transmit(huart, (uint8_t*)str, strlen(str), 1000);

	  if(status == 0x00)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_CRC_DISABLED\n\r", strlen("RF24_CRC_DISABLED\n\r"), 1000);
	  }
	  else if(status == 0x01)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_CRC_8\n\r", strlen("RF24_CRC_8\n\r"), 1000);
	  }
	  else if(status == 0x02)
	  {
		  HAL_UART_Transmit(huart, (uint8_t*)"RF24_CRC_16\n\r", strlen("RF24_CRC_16\n\r"), 1000);
	  }
}

void PrintNRFExtra(UART_HandleTypeDef* huart)
{
	  //HAL_Delay(1000);
	  uint8_t dt_reg = 0;
	  char str1[60]{};

	  dt_reg = read_register(NRF_CONFIG);

	  //sprintf(str1,"CONFIG: %02X \r\n",dt_reg);
	  //HAL_UART_Transmit(huart,(uint8_t*)str1,strlen(str1),0x1000);

	  printf("CONFIG: %02X \r\n", dt_reg);

	  dt_reg = 0;
	  dt_reg = read_register(EN_AA);

	  printf("EN_AA: %02X \r\n", dt_reg);

	  //sprintf(str1,"EN_AA: %02X \r\n",dt_reg);
	  //HAL_UART_Transmit(huart,(uint8_t*)str1,strlen(str1),0x1000);

	  dt_reg = 0;
	  dt_reg = read_register(EN_RXADDR);

	  sprintf(str1,"EN_RXADDR: 0x%02X\r\n",dt_reg);

	  HAL_UART_Transmit(huart,(uint8_t*)str1,strlen(str1),0x1000);

	  dt_reg = 0;
	  dt_reg = read_register(NRF_STATUS);

	  sprintf(str1,"STATUS: 0x%02X\r\n",dt_reg);

	  HAL_UART_Transmit(huart,(uint8_t*)str1,strlen(str1),0x1000);

	  dt_reg = 0;
	  dt_reg = read_register(RF_SETUP);

	  sprintf(str1,"RF_SETUP: 0x%02X\r\n",dt_reg);



}

class NRFCom : public ConsoleCommand
{
protected:
	UART_HandleTypeDef* huart;
public:
	NRFCom(const StaticText32& my_name, const StaticText32& descr, UART_HandleTypeDef* huart)
		: ConsoleCommand{ my_name, descr }, huart{ huart }
	{
	}
	void Handle(const StaticListView<StaticText32>& args) const override
	{
		if (args.size() == 2)
		{
			if (args[1] == "info")
			{
				PrintNRFInfo(huart);
				return;
			}
			else if (args[1] == "extra")
			{
				PrintNRFExtra(huart);
				return;
			}
		}
		printf("Invalid args\n");
	}
};


class AllocCom : public ConsoleCommand
{
public:
	AllocCom(const StaticText32& my_name, const StaticText32& descr)
		: ConsoleCommand{ my_name, descr }
	{
	}
	void Handle(const StaticListView<StaticText32>& args) const override
	{
		//printf("CommonAllocator: %f\n", CommonAllocator.GetPercentage());
		//printf("SystemAllocator: %f\n", SystemAllocator.GetPercentage());
		//printf("API_Allocator: %f\n", .GetPercentage());
	}
};

#endif

// ----------------------------------------------------------------------------------------------------

#include "Web/WebQueueRxTxTask.hpp"
#include "ProjectSettings/ProjectSettings.hpp"

#if defined (USE_HAL_DRIVER)
#include <LetoOS/UART/UART_console_init.hpp>
#endif

#include <LetoOS/Auth/AuthHandler.hpp>
#include <LetoOS/Auth/AuthScene.hpp>
#include <LetoOS/VirtualConsole/VirtualConsole.hpp>
#include <LetoOS/System/SystemDisplay.hpp>

void Application::InitOnSystemModeChanged()
{
	if (!SystemModeChanged())
		return;

	SystemMode mode = GetSystemMode();

	PriorityTaskSheduler::Clear();
	SystemSceneManager::Instance().ClearScenes();

	SystemAllocator.Clear();

	InitSystemTasks();

	if (mode == SystemMode::AUTH)
	{
		SystemSceneManager::Instance().AddSceneBuilder<AuthScene>(1, &SerialNumber);
		SystemSceneManager::Instance().SwitchScene(1);
		VirtualConsole::Instance().Print("Auth Init", GreenColor);
	}
	else if (mode == SystemMode::ADMIN)
	{
		InitSystemScenes();
		VirtualConsole::Instance().Print("Admin Init", GreenColor);
	}
	else if (mode == SystemMode::USER)
	{
		InitUserTasks();
		InitUserScenes();

		Account acc;
		if (AuthHandler::Instance().GetCurrentAccount(acc))
			VirtualConsole::Instance().Printf("User %d Init", GreenColor, acc.ID);
		else
		{
			VirtualConsole::Instance().Print("User Init", GreenColor);
			VirtualConsole::Instance().Print("Get ID failed", RedColor);
		}
	}
}

#include <LetoOS/Time/DateTime.hpp>
#include <LetoOS/System/DebugMode.hpp>
#include <LetoOS/VirtualConsole/VirtualConsole.hpp>

#ifndef USE_HAL_DRIVER

#include <LetoOS/FatFs/low_level/ff_pc.hpp>

#else

#include <stdarg.h>
#include <LetoOS/FatFs/low_level/ff.h>
#include <LetoOS/SDCard/sdcard.h>
#include <LetoOS/ST7735/low_level/ST7735.h>

#endif

#include <LetoOS/FatFs/FatFsTest.hpp>
#include <LetoOS/System/DeviceID.hpp>
#include <LetoOS/System/SystemLanguage.hpp>

#include "ProjectScenes/SceneID.hpp"
#include "Common/ProjectHandlers.h"

#include <LetoOS/AppLoader/AppScene.hpp>
#include <LetoOS/Fonts/InitFonts.hpp>

void __TIM1_Handler()
{
	if (!SysInstance) return;
	for (UserInputDevice* user_input : SysInstance->UserInputs)
			user_input->Tick();
}

void Application::Init()
{
//	__HAL_TIM_CLEAR_FLAG(htim, TIM_SR_UIF);
//	HAL_TIM_Base_Start_IT(htim);
	printf("init\n");

	SysInstance = this;
	TIM1_Handler = &__TIM1_Handler; 

	SystemDisplay = &display;
	DisplayStackGuard = &display_guard;
	
	InitExtDev();
	InitFonts();

#ifndef USE_HAL_DRIVER
	fatfs_image_initialize(arg_parser.FindArg("--client") ? "client.img" : "server.img");
#endif

	// Инициализация настроек обязательно должна идти перед остальными,
	// поскольку на них может опираться инициализации периферии и прочего
	SystemStorage.Init(eeprom_24c_08);

	DateTime::InitCells(&RTC_Settings::LastExactDateTime, &RTC_Settings::PPM);

	SetDeviceID(SerialNumber.GetOrDefault());
	InitDebugModeCell(&DebugMode);
	InitSystemLanguageCell(&SystemLanguage);

	// Инициализация обработчика аутентификации и авторизации
	AuthHandler::Instance().Init(AuthHandlerStart, SystemStorage, 7, 0x0400, 0x0400);
	
	// Подсчет количества запусков
	StartsCount.Set(StartsCount.GetOrDefault() + 1);

	TimeUtils::Init(10000);

#ifndef USE_HAL_DRIVER
	TimeUtils::SetStartMs(TimeUtils::GetCurrentMs());

	FileConfig::SetConfigRootPath();
	FileConfig::SetBool("system", "reboot", false);
#else
	DateTime::Init(hrtc);

	if (UARTConsoleOnStart.GetOrDefault())
		uart_log_init(huart_console);

	static const I2CCom 		i2c_com		("i2c", "i2c command", hi2c);
	static const NRFCom 		nrf_com		("nrf", "nrf command", huart_console);
	static const PrintCommand 	print_com	("print", "dummy command");
	static const AllocCom 		alloc_com	("alloc", "alloc info");

	CommandHandler::RegConsoleCommand(&i2c_com);
	CommandHandler::RegConsoleCommand(&nrf_com);
	CommandHandler::RegConsoleCommand(&print_com);
	CommandHandler::RegConsoleCommand(&alloc_com);
#endif

	display.Init();

	// Инициалиация пользовательского ввода
	InitInput();

	// Установить режим аутентификации
	SetSystemMode(SystemMode::AUTH);

#ifndef USE_HAL_DRIVER

	if (arg_parser.FindArg("--user"))
	{
		std::string auth_idx = arg_parser.FindValue("--user", "0");
		int idx = auth_idx[0] - '0';

		// На чистом eeprom аккаунтов нет, и --user не может войти: цикл ниже
		// не выполняется ни разу, а вместе с ним пропускаются сцены пользователя.
		// Тестовый аккаунт заводится, чтобы отладочный запуск работал без
		// прохождения первичной настройки.
		if (AuthHandler::Instance().GetAccounts().Empty())
		{
			uint32_t test_ID = 0;
			if (AuthHandler::Instance().CreateAccount(StaticText32{ "Test" }, 0, test_ID))
				VirtualConsole::Instance().Printf("Test account %u created", GreenColor, test_ID);
		}

		int cnt_idx = 0;
		for (const Account& account : AuthHandler::Instance().GetAccounts())
		{
			if (cnt_idx == idx)
			{
				AuthHandler::Instance().Login(account.ID);
				SetSystemMode(SystemMode::USER);
				InitOnSystemModeChanged();
				SystemSceneManager::Instance().SwitchScene(SceneID::MAIN);
				SystemSceneManager::Instance().Loop();
				break;
			}
			cnt_idx++;
		}

		if (arg_parser.FindArg("--game"))
		{
			std::string game = arg_parser.FindValue("--game", "");
			SetAppPath(game.c_str());
			SystemSceneManager::Instance().SwitchScene(SceneID::GAMES_CENTER);
			SystemSceneManager::Instance().Loop();
			SystemSceneManager::Instance().SwitchScene(SceneID::APP_SCENE);
		}
	}

#endif
}

#include <LetoOS/NRF24L01/NRF24L01_data.hpp>

bool Application::Loop()
{
	SystemStackGuardLoop();
	PriorityTaskSheduler::Shedule();
	NRF24L01::Scanner.Loop();

// #ifdef __LINUX__
// 	qapp->processEvents();
// #endif

	// Если изменился режим работы системы, производится переинициализация
	InitOnSystemModeChanged();

	bool loopOK = true;
	loopOK &= display.IsOpen();
	loopOK &= !rebootFlag;
	return loopOK;
}

bool Application::GetRebootFlag() const
{
	return rebootFlag;
}

#include <LetoOS/Input/Devices/DiscreteSignalDevice.hpp>
#include <LetoOS/Input/Devices/ButtonDevice.hpp>
#include <LetoOS/Input/Devices/EncoderDevice.hpp>
#include <LetoOS/Input/Devices/UserInputDevice.hpp>
#include <LetoOS/Input/KeyCodePC.hpp>

#include <Input/SystemInputID.hpp>

void Application::InitInput()
{
	static bool inited = false;
	if (inited)
		return;
	inited = true;

//// Инициализация дискретного сигнала 1
//	DiscreteSignal* ds1 = new DiscreteSignal(1);
//	UserInputs[UserInputsCount++] = ds1;
//#ifdef USE_HAL_DRIVER
//	ds1->Init("ds1", PORT_BTN_2_GPIO_Port, PORT_BTN_2_Pin);
//#else
//	ds1->Init("ds1");
//#endif

	// Создание объектов кнопок
	static ButtonDevice buttons[7]{};

	// Инициализация кнопок
#ifdef USE_HAL_DRIVER
	buttons[0].Init(SYSTEM_BTN_UP, BTN_1_GPIO_Port, BTN_1_Pin);
	buttons[1].Init(SYSTEM_BTN_DOWN, BTN_2_GPIO_Port, BTN_2_Pin);
	buttons[2].Init(SYSTEM_BTN_LEFT, BTN_3_GPIO_Port, BTN_3_Pin);
	buttons[3].Init(SYSTEM_BTN_RIGHT, BTN_4_GPIO_Port, BTN_4_Pin);
	buttons[4].Init(SYSTEM_BTN_ENTER, BTN_5_GPIO_Port, BTN_5_Pin);
	buttons[5].Init(SYSTEM_BTN_MENU, BTN_6_GPIO_Port, BTN_6_Pin);
	buttons[6].Init(SYSTEM_BTN_ALT, BTN_7_GPIO_Port, BTN_7_Pin);
#else
	using namespace KeyCodePC;

	buttons[0].Init(SYSTEM_BTN_UP, KEY_UP);
	buttons[1].Init(SYSTEM_BTN_DOWN, KEY_DOWN);
	buttons[2].Init(SYSTEM_BTN_LEFT, KEY_LEFT);
	buttons[3].Init(SYSTEM_BTN_RIGHT, KEY_RIGHT);
	buttons[4].Init(SYSTEM_BTN_ENTER, KEY_RETURN);
	buttons[5].Init(SYSTEM_BTN_MENU, KEY_ESCAPE);
	buttons[6].Init(SYSTEM_BTN_ALT, KEY_SPACE);

	// Дублеры событий с помощью мыши и WASD
	static ButtonDevice add_button[5]{};

	add_button[0].Init(SYSTEM_BTN_UP, KEY_W);
	add_button[1].Init(SYSTEM_BTN_DOWN, KEY_S);
	add_button[2].Init(SYSTEM_BTN_LEFT, KEY_A);
	add_button[3].Init(SYSTEM_BTN_RIGHT, KEY_D);
	add_button[4].Init(SYSTEM_BTN_ENTER, KEY_MBUTTON);
	//add_button[1].Init(SYSTEM_BTN_LET, KEY_LBUTTON);
	//add_button[2].Init(SYSTEM_BTN_RIGHT, KEY_RBUTTON);

	for (ButtonDevice& button : add_button)
		UserInputs.Push(&button);

#endif

	for (ButtonDevice& button : buttons)
		UserInputs.Push(&button);

	// Создание и инициализация энкодера
	static EncoderDevice encoder1{};

#ifdef USE_HAL_DRIVER
	encoder1.Init(SYSTEM_ENC_MAIN, ENC_CLK_GPIO_Port, ENC_CLK_Pin, ENC_DT_GPIO_Port, ENC_DT_Pin);
#else
	encoder1.Init(SYSTEM_ENC_MAIN, 189, 187, true);
#endif

	encoder1.SetReverse(EncoderReverse.GetOrDefault());

	UserInputs.Push(&encoder1);

	StackGuard guard{};
	
	SystemStackGuard = (StackGuard*) malloc(sizeof(StackGuard));
	memcpy(SystemStackGuard, &guard, sizeof(StackGuard));

	//SystemStackGuard1 = new StackGuard;

	//#define TEST_STACK_GUARD

#if !defined(USE_HAL_DRIVER) && defined(TEST_STACK_GUARD)
	uint32_t* ptr = (uint32_t*) SystemStackGuard1;
	ptr += 40;

	memset(ptr, 0, 4);
#endif
}

#include <LetoOS/SDCard/SDCard_ExtDevice.hpp>
#include <LetoOS/ST7735/ST7735_ExtDevice.hpp>
#include <LetoOS/NRF24L01/nRF24L01_ExtDevice.hpp>

void Application::InitExtDev()
{
	{
		static SDCard_ExtDevice dev;
		sdcard_extdev = &dev;
		ExtDevices.push_back(&dev);
	}
	{
		static ST7735_ExtDevice dev;
		st7735_extdev = &dev;
		ExtDevices.push_back(&dev);
	}
	{
		static nRF24L01_ExtDevice dev;
		nrf24l01_extdev = &dev;
		ExtDevices.push_back(&dev);
	}
}

#include "ProjectScenes/DebugScene.hpp"
#include "ProjectScenes/EEPROMScene.hpp"
#include "ProjectScenes/MainScene.hpp"
#include "ProjectScenes/WelcomeScene.hpp"
#include "ProjectScenes/EyesScene.hpp"
#include "ProjectScenes/SystemScene.hpp"
#include "ProjectSettings/ProjectSettingsScene.hpp"
#include "ProjectSettings/ProjectSettingsScene2.hpp"

//#include <Battleship/Make.hpp>
//#include <LifeGame/Make.hpp>
//#include <PingPong/Make.hpp>
//#include <TicTacToe/Make.hpp>
//#include <Tanks/Make.hpp>

#include <LetoOS/Auth/Account_EditScene.hpp>
#include <LetoOS/Auth/Account_DeleteScene.hpp>
#include <LetoOS/Auth/Account_SettingScene.hpp>
#include <LetoOS/FatFs/FileManager.hpp>
#include <LetoOS/AppLoader/AppScene.hpp>
#include <LetoOS/GamesSupport/GameCenter.hpp>

#include <LetoUI/Base/UI_Root.hpp>
#include <LetoUI/EXPERIMENTS/TestUI.hpp>
#include <LetoOS/Scenes/TestLanding1.hpp>

#include <LetoOS/System/IndigoScreen.hpp>

void test_callback()
{
	CrashIndigoScreen("Test message @#$", "Test data 123");
}

void Application::InitUserScenes()
{
	// ============================== MAIN SCENES ==============================

	// Кадр с настройками 
	SystemSceneManager::Instance().AddSceneBuilder<ProjectSettingsScene>(SceneID::SETTINGS);

	// Кадр с задачами (системный)
	SystemSceneManager::Instance().AddSceneBuilder<SystemScene>(SceneID::SYSTEM);

	// Изменение аккаунта
	SystemSceneManager::Instance().AddSceneBuilder<Account_EditScene>(SceneID::EDIT_ACCOUNT);

	// Удаление аккаунта
	SystemSceneManager::Instance().AddSceneBuilder<Account_DeleteScene>(SceneID::DELETE_ACCOUNT);

	// Настройка аккаунта
	SystemSceneManager::Instance().AddSceneBuilder<Account_SettingScene>(
		SceneID::SETTING_ACCOUNT, 
		(uint32_t) SceneID::EDIT_ACCOUNT, 
		(uint32_t) SceneID::DELETE_ACCOUNT);
	
	SystemSceneManager::Instance().AddSceneBuilder<AppScene>(SceneID::APP_SCENE);

	// Игровой центр
	SystemSceneManager::Instance().AddSceneBuilder<GameCenter>(SceneID::GAMES_CENTER, (uint32_t) SceneID::APP_SCENE);

	// Кадр "Файловый менеджер"
	SystemSceneManager::Instance().AddSceneBuilder<FileManager>(SceneID::FILE_MANAGER);

	// ===========================================================================

	// Кадр с выбором других кадров
	SystemSceneManager::Instance().AddSceneBuilder<MainScene>(SceneID::MAIN);

	// Кадр приветствия
	SystemSceneManager::Instance().AddSceneBuilder<WelcomeScene>(SceneID::WELCOME);

	// Кадр с "глазками"
	SystemSceneManager::Instance().AddSceneBuilder<EyesScene>(SceneID::EYES);

	NEW_LETO_UI_USING
	
	SystemSceneManager::Instance().AddSceneBuilder<TestContainer_Scene>(SceneID::NEW_UI_TEST, &test_callback);

	static UI_Root parent{leto_api_v1->Globals->GetAllocator()};
	SystemSceneManager::Instance().AddSceneBuilder<TestLanding1>(SceneID::OS_UI_TEST, static_cast<UI_Object*>(&parent));

	SystemSceneManager::Instance().SwitchScene(SceneID::WELCOME);
}


// ============================== Инициализация задач ==============================

#include "Common/ProjectGraphs.hpp"

#include <LetoOS/NRF24L01/nRF24L01_ReadTask.hpp>

class ResearchEncoderTask : public PriorityTask
{
public:
	ResearchEncoderTask(StaticText32 name, uint32_t period_ms, uint8_t priority)
		: PriorityTask{ name, period_ms, priority }
	{
	}

	bool Do() override
	{
		bool clk = false, dt = false;
#ifdef USE_HAL_DRIVER
		clk = !HAL_GPIO_ReadPin(ENC_CLK_GPIO_Port, ENC_CLK_Pin);
		dt = !HAL_GPIO_ReadPin(ENC_DT_GPIO_Port, ENC_DT_Pin);
#endif

		DEBUG_ENCODER_CLK.AddValue(clk);
		DEBUG_ENCODER_DT.AddValue(dt);

		return true;
	}

};

#include <LetoOS/System/SystemTestScene.hpp>

void Application::InitSystemScenes()
{
	// ============================== MAIN SCENES ==============================

	// Кадр "EEPROM"
	SystemSceneManager::Instance().AddSceneBuilder<EEPROMScene>(SceneID::EEPROM, &eeprom_24c_08);

	// Кадр "Debug"
	SystemSceneManager::Instance().AddSceneBuilder<DebugScene>(SceneID::DEBUG_SCENE);

	// Кадр с задачами (системный)
	SystemSceneManager::Instance().AddSceneBuilder<SystemScene>(SceneID::SYSTEM);

	// Кадр с настройками 
	SystemSceneManager::Instance().AddSceneBuilder<ProjectSettingsScene>(SceneID::SETTINGS);

	// Кадр с настройками №2
	SystemSceneManager::Instance().AddSceneBuilder<ProjectSettingsScene2>(SceneID::SETTINGS2);

	// Кадр "Тест"
	SystemSceneManager::Instance().AddSceneBuilder<SystemTestScene>(SceneID::TEST_SCENE);

	// Кадр "Файловый менеджер"
	SystemSceneManager::Instance().AddSceneBuilder<FileManager>(SceneID::FILE_MANAGER);

	// ===========================================================================

	// Кадр с выбором других кадров
	SystemSceneManager::Instance().AddSceneBuilder<MainScene>(SceneID::MAIN);

	SystemSceneManager::Instance().SwitchScene(SceneID::MAIN);
}

#include <LetoOS/Time/DateTimeServer.hpp>
#include <LetoOS/FatFs/FatFsTask.hpp>
#include <LetoOS/ExtDevice/ExtDeviceProcessor.hpp>

void Application::InitSystemTasks()
{
	// Под HAL пока ничего не делает, под WIN обрабатывает входящие события окна
	PriorityTaskSheduler::AddTask<IDisplay_LoopTask>("SCRN_L", 10, 45, &display);
	PriorityTaskSheduler::AddTask<IDisplay_RenderTask>("SCRN_D", 10, 35, &display);

#ifndef __STM32__
	PriorityTaskSheduler::AddTask<UserInputTickTask>("INPUT", 4, 50, 		StaticListView<UserInputDevice*>{ UserInputs });
#endif
	PriorityTaskSheduler::AddTask<UserInputPopEventTask>("INPUT2", 20, 15, 	StaticListView<UserInputDevice*>{ UserInputs });

	PriorityTaskSheduler::AddTask<ResearchEncoderTask>("ENC_TSK", 10, 40);
	PriorityTaskSheduler::AddTask<nRF24L01_ReadTask>("NRF_ST", 300, 10);
	PriorityTaskSheduler::AddTask<FatFsTask>("FF_TSK", 100, 25, sdcard_extdev);

	PriorityTaskSheduler::AddTask<DateTimeServer>("DT_SERV", 10, 50);

	ExtDeviceProcessor* extdev_proc = PriorityTaskSheduler::AddTask<ExtDeviceProcessor>("EXTDEV_P", 200, 50);
	for (ExtDevice* dev : ExtDevices)
		extdev_proc->AddExtDevice(dev);
}

#include <LetoOS/Web/WebDevicesTask.hpp>

#include <LetoOS/LetoAPI_V1_System/Web/WebManager.hpp>
#include <LetoOS/LetoAPI_V1_System/Lobby/LobbyTask.hpp>

void Application::InitUserTasks()
{
	// Высокий приоритет + редкая выдача
	WebDevicesTask* web_devices_task = PriorityTaskSheduler::AddTask<WebDevicesTask>("SYN_DEVS", 500, 50);

	WebQueueRxTxTask* web = PriorityTaskSheduler::AddTask<WebQueueRxTxTask>("WEB", 50, 25);
#ifdef USE_HAL_DRIVER
	web->Init(huart_web);
#elif defined(_WIN32)
	bool server = !arg_parser.FindArg("--client") && !arg_parser.FindArg("-c");
	web->Init(server, "web");
#endif

	PriorityTaskSheduler::AddTask<LobbyTask>("LOBBY", 50, 30);
}

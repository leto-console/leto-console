/*
 * ProjectSetting.hpp
 *
 *  Created on: Dec 12, 2025
 *      Author: Timur
 */

#ifndef INC_SETTINGS_PROJECT_SETTING_HPP_
#define INC_SETTINGS_PROJECT_SETTING_HPP_

#include <LetoOS/Storage/StoredDataCell.hpp>
#include <LetoOS/Storage/Storage.hpp>
#include <LetoOS/Storage/NamedSpace.hpp>
#include <LetoOS/Storage/NamedDataCell.hpp>
#include <LetoOS/Time/DateTime.hpp>

#include <Data/IDataCell.hpp>

#include <cstdint>
#include <Data/StaticText.hpp>

#include <LetoAPI_V1/Globals/LetoLanguage_V1.h>

// --------------------------------------------------

// Держатель настроек
extern Storage SystemStorage;

// -------------------- Системные настройки --------------------

constexpr uint16_t AuthHandlerStart = 0x00;
constexpr uint16_t SystemSettingsStart = 0x32;

// Количество запусков устройства
extern StoredDataCell<uint32_t>			StartsCount;

// Настройка энкодера
extern StoredDataCell<bool>				EncoderReverse;

// Включение консоли по UART
extern StoredDataCell<bool>				UARTConsoleOnStart;

// Включение снегопада
extern StoredDataCell<bool>				EnableSnowfall;

// Режим отладки
extern StoredDataCell<bool>				DebugMode;

// Язык системы
extern StoredDataCell<LetoLanguage_V1>	SystemLanguage;

// Серийный номер устройства
extern StoredDataCell<uint32_t>			SerialNumber;

namespace NRF24L01
{
	extern StoredDataCell<uint8_t> RxPipe;
	extern StoredDataCell<uint8_t> TxPipe;
	extern StoredDataCell<uint8_t> Channel;
}

namespace RTC_Settings
{
	extern StoredDataCell<DateTimeStruct> LastExactDateTime;
	extern StoredDataCell<PPM_Info> PPM;
}

#endif

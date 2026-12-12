#include "WelcomeScene.hpp"

#include "ProjectScenes/SceneID.hpp"
#include <DrawFunctions/DrawRectangle.hpp>
#include <SceneManager/ISceneManager.hpp>

#include <LetoFunctions/Draw.hpp>
#include <LetoFunctions/Font.hpp>

#include <LetoOS/Auth/AuthHandler.hpp>

WelcomeScene::WelcomeScene(ISceneManager* scene_manager) : CommonScene{scene_manager}
{
}

void WelcomeScene::OnShow()
{
	timer.Start(1500);

	Account account;
	if (AuthHandler::Instance().GetCurrentAccount(account))
		name = account.Name;
}

void WelcomeScene::Draw(IScreen& screen)
{
	using namespace leto::graphics;
	LetoScreen_V1* scrn = IScreen::ToHandle(&screen);
	const LetoFont_V1* font = leto::font::FindFont(7, LFT_V1_MONO_NORMAL);

	StaticText32 text = "ДОБРО";
	DrawString(scrn, {80 - static_cast<int>(leto::graphics::GetTextWidth(text, font)) / 2, 26}, text, font, WhiteColor, BlackColor);
	text = "ПОЖАЛОВАТЬ!";
	DrawString(scrn, {80 - static_cast<int>(leto::graphics::GetTextWidth(text, font)) / 2, 36}, text, font, WhiteColor, BlackColor);

	//DrawRectangle(
	//	screen,
	//	{ 64 - leto::graphics::GetTextWidth(name, font) / 2, 40 - 1 },
	//	{ 64 + leto::graphics::GetTextWidth(name, font) / 2, 40 + leto::font::GetHeight(font) },
	//	WhiteColor
	//);
//
	DrawString(scrn, {80 - static_cast<int>(leto::graphics::GetTextWidth(name, font)) / 2, 50}, name, font, BlackColor, WhiteColor);
}

void WelcomeScene::Loop()
{
	if (timer.Expired())
		scene_manager->SwitchScene(SceneID::EYES);
}

bool WelcomeScene::ProcessInput(const AppEvent& event)
{
	if (ButtonEvent::IsPressed(event))
	{
		scene_manager->SwitchScene(SceneID::EYES);
		return true;
	}

	return false;
}


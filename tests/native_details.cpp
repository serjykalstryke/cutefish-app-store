#define main cutefish_app_store_program_main
#include "../src/main.cpp"
#undef main
#include "preferences_fixture.h"
#include <cassert>
#include <ui/test_input.h>
#include <ui/keys.h>

template<class T> static T* findView(ui::View* root,std::function<bool(T*)> match) {
    if(auto* view=dynamic_cast<T*>(root);view && match(view))return view;
    for(auto& child:root->children())if(auto* view=findView<T>(child.get(),match))return view;
    return nullptr;
}
static ui::Label* findLabel(ui::View* root,const std::string& text) {
    return findView<ui::Label>(root,[&](auto* label){return label->text()==text;});
}
static void click(ui::Window& window,ui::View* view) {
    assert(view);
    for(auto* parent=view->parent();parent;parent=parent->parent())if(auto* scroll=dynamic_cast<ui::ScrollView*>(parent)){
        auto point=view->mapToWindow({0,0});auto origin=scroll->contentView()->mapToWindow({0,0});
        scroll->ensureVisible({point.x-origin.x,point.y-origin.y,view->geometry().width,view->geometry().height});
    }
    window.grab();auto point=view->mapToWindow({view->geometry().width/2,view->geometry().height/2});ui::TestInput::click(window,point);
}

static void checkPaneSizes(ui::Window &window, ui::ImageView *preview)
{
    auto *root = window.contentView();
    auto *row = findView<AppRow>(root, [](auto *) { return true; });
    auto *details = findView<ui::ScrollView>(root, [](auto *view) { return findLabel(view, "Screenshots"); });
    assert(row && details);

    const auto original = window.size();
    assert(row->geometry().width == 378);
    assert(details->geometry().width == 560);
    assert(preview->geometry().width == 520);
    assert(preview->geometry().height == 270);

    window.resize({1000, 700});
    window.grab();
    assert(row->geometry().width == 326);
    assert(details->geometry().width == 412);
    assert(preview->geometry().height == 209);

    window.resize({1440, 900});
    window.grab();
    assert(row->geometry().width == 578);
    assert(details->geometry().width == 600);
    assert(preview->geometry().height == 270);

    auto *workspace = findView<CatalogWorkspace>(root, [](auto *) { return true; });
    assert(workspace && workspace->details == details);
    window.resize({960, 476});
    window.grab();
    assert(row->geometry().width >= 326);
    assert(details->geometry().width >= 412);
    assert(workspace->results->geometry().right() < details->geometry().x);
    assert(details->geometry().right() <= workspace->geometry().width);

    for (const ui::SizeF bounds : {ui::SizeF{600, 850}, ui::SizeF{540, 460}})
    {
        window.resize(bounds);
        window.grab();
        assert(details->geometry().width == workspace->geometry().width);
        assert(workspace->results->geometry().height >= row->geometry().height);
        assert(workspace->results->geometry().bottom() < details->geometry().y);
        assert(details->geometry().bottom() <= workspace->geometry().height);
        assert(details->mapToWindow({0, details->geometry().height}).y <= bounds.height);
    }

    window.resize(original);
    window.grab();
    assert(details->geometry().width == 560);
}

static ui::Window *screenshotViewer(ui::Application &app, ui::Window &window)
{
    auto *viewer = app.windows().front();
    if (viewer == &window)
        viewer = app.windows().back();
    viewer->grab();
    assert(viewer->size().width <= window.size().width);
    assert(viewer->size().height <= window.size().height);
    auto *dialog = viewer->contentView();
    auto *close = findLabel(dialog, "Close");
    assert(close && close->mapToWindow({0, close->geometry().height}).y <= viewer->size().height);
    assert(findLabel(dialog, "Second screenshot"));
    auto *image = findView<ui::ImageView>(dialog, [](auto *) { return true; });
    assert(image && image->geometry().height > 270);
    return viewer;
}

static void checkScreenshotNavigation(ui::Window &viewer)
{
    auto *dialog = viewer.contentView();
    ui::TestInput::setKeyboardFocus(viewer, true);
    ui::TestInput::typeKey(viewer, ui::key::Left);
    assert(findLabel(dialog, "First screenshot"));
    assert(findLabel(dialog, "1 / 2"));
    ui::TestInput::typeKey(viewer, ui::key::Right);
    assert(findLabel(dialog, "Second screenshot"));
    auto *next = findView<ui::Button>(dialog, [](auto *b) { return b->toolTip() == "Next screenshot"; });
    click(viewer, next);
    assert(findLabel(dialog, "First screenshot"));
    ui::TestInput::typeKey(viewer, ui::key::Escape);
}

int main(int argc,char** argv) {
    isolatePreferences("native_details");
    bool live=argc>1 && std::string(argv[1])=="--live";
    if(live)std::filesystem::create_directories("outputs");
    std::filesystem::create_directories("work/details-fixture");
    if(!live){
        std::string backend=(std::filesystem::path(__FILE__).parent_path()/"details_fixture.py").string();
        setenv("CUTEFISH_APP_STORE_BACKEND",backend.c_str(),1);
        auto temp=std::filesystem::absolute("work/details-fixture").string();setenv("APP_STORE_DETAILS_FIXTURE_DIR",temp.c_str(),1);
        std::filesystem::remove("work/details-fixture/launch.json");
    }
    ui::Application app(argc,argv,ui::Application::Platform::Headless);
    AppStore store(app,false);store.show();auto& window=store.window();window.grab();
    assert(app.mainMenu());assert(app.mainMenu()->submenu(0)->role()==ui::MenuRole::Application);
    assert(app.mainMenu()->submenu(1));assert(app.mainMenu()->submenu(2));
    assert(findLabel(window.contentView(), DefaultStoreName));
    auto *header = findView<ui::WindowHeader>(window.contentView(), [](auto *) { return true; });
    assert(header);
    assert(header->mapToWindow({0, 0}).y == 0);
    assert(header->geometry().width == window.size().width);
    assert(header->geometry().height == 40);
    assert(header->buttonsTop() == (header->geometry().height - StoreFrame::ControlSize) / 2);
    auto* search=findView<ui::SearchField>(window.contentView(),[](auto*){return true;});
    click(window,search);ui::TestInput::setKeyboardFocus(window,true);ui::TestInput::typeText(window,live?"firefox":"example");
    base::Timer poll(&app.loop());int stage=0,ticks=0;
    poll.onTimeout=[&]{
        if(++ticks>250){std::cerr<<"Timed out waiting for details stage "<<stage<<"\n";app.quit(1);return;}
        window.grab();auto* root=window.contentView();
        if(stage==0 && findLabel(root,live?"Mozilla":"Example Team") && findLabel(root,"Screenshots") && !findLabel(root,"Loading app details…")){
            auto* image=findView<ui::ImageView>(root,[](auto* view){return view->status()==ui::ImageView::Status::Ready;});
            if(!image)return;
            if(live){assert(window.grab().savePng("outputs/app-details.png"));std::cout<<"Live Firefox details, publisher, icon and screenshot rendered.\n";app.quit();return;}
            checkPaneSizes(window, image);
            assert(findLabel(root,"Open"));assert(findLabel(root,"Remove"));assert(findLabel(root,"1 / 2"));
            click(window,findLabel(root,"Open"));stage=1;
        } else if(stage==1 && std::filesystem::exists("work/details-fixture/launch.json")){
            auto* combo=findView<ui::ComboBox>(root,[](auto* view){return view->items().size()==2 && view->items()[0].starts_with("Flatpak");});assert(combo);
            combo->setCurrentIndex(1);combo->onActivated(1);stage=2;
        } else if(stage==2 && findLabel(root,"Example Team") && findLabel(root,"Install") && !findLabel(root,"Loading app details…")){
            assert(!findLabel(root,"Open"));assert(findLabel(root,"Available"));assert(findLabel(root,"Second screenshot")==nullptr);
            auto* next=findView<ui::Button>(root,[](auto* button){return button->toolTip()=="Next screenshot";});
            click(window,next);assert(findLabel(root,"2 / 2"));assert(findLabel(root,"Second screenshot"));
            auto *preview = findView<GalleryPreview>(root, [](auto *) { return true; });
            assert(preview);
            auto *button = findView<ScreenshotButton>(preview, [](auto *) { return true; });
            assert(button && button->cursorShape() == ui::CursorShape::ZoomIn);
            assert(!findLabel(root, "Enlarge…"));
            window.resize({960, 476});
            window.grab();
            click(window, preview);
            stage = 3;
        }
        else if ((stage == 3 || stage == 5) && app.windows().size() == 2)
        {
            auto *viewer = screenshotViewer(app, window);
            if (stage == 3)
            {
                checkScreenshotNavigation(*viewer);
                stage = 4;
            }
            else
            {
                click(*viewer, findLabel(viewer->contentView(), "Close"));
                stage = 6;
            }
        }
        else if (stage == 4 && app.windows().size() == 1)
        {
            window.resize({600, 850});
            window.grab();
            assert(findLabel(root, "Second screenshot"));
            assert(findLabel(root, "Install"));
            auto *button = findView<ScreenshotButton>(root, [](auto *) { return true; });
            assert(button);
            ui::TestInput::setKeyboardFocus(window, true);
            button->setFocus(ui::FocusReason::Keyboard);
            assert(button->hasVisibleFocus());
            ui::TestInput::typeKey(window, ui::key::Space);
            stage = 5;
        }
        else if (stage == 6 && app.windows().size() == 1)
        {
            assert(findLabel(root, "2 / 2"));
            assert(search->text() == "example");
            std::cout << "Native details, source switching, Open dispatch, screenshot viewer and navigation passed.\n";
            app.quit();
        }
    };
    poll.start(100ms);return app.run();
}

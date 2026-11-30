#    Copyright 2025 Menno Hölscher
#
#    This file is part of carereport.

#    carereport is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as published
#    by the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.

#    carereport is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Lesser General Public License for more details.

#    You should have received a copy of the GNU Lesser General Public License
#    along with carereport.  If not, see <http://www.gnu.org/licenses/>.
from datetime import date, timedelta
import unittest
import pytest
from PyQt6.QtCore import (Qt, QEventLoop)
from PyQt6.QtWidgets import QTableWidgetSelectionRange
from PyQt6.QtTest import QSignalSpy
import carereport as cr
from carereport import (Patient, DietHeader, DietLines, session)
from carereport.views.care_app import (mainwindow, app)
from carereport.views.patient_views import (PatientView)
# from carereport.views.dietheader import Ui_DietHeaderWidget
from carereport.views.scripts_diet import (CreateDiet, UpdateDiet,
                                           UpdateDietLines, DietListWidget,
                                           diet_list_maint)
from carereport.views.diet_views import (DietView, DietLineView)


class TestCreateDietHeader(unittest.TestCase):

    def setUp(self):

        self.patient1 = Patient(surname="Toivonen",
                                initials="K.F.",
                                birthdate=date(1951, 7, 12),
                                sex="M")
        self.patient1_view = PatientView.from_patient(self.patient1)
        self.full_form = mainwindow.centralWidget()
        self.diet = CreateDiet(DietView(patient=self.patient1_view))

    def tearDown(self):

        mainwindow.close()

    def test_created_header_has_view(self):
        """ Creating a header creates a diet header view """

        self.assertTrue(hasattr(self.diet, "diet_view"),
                        "No attribute for diet header")
        self.assertEqual(type(self.diet.diet_view),
                         DietView,
                         "Incorrect type for view")

    def test_update_header_view(self):
        """ Update the header view from the diet update window """

        CheckState = Qt.CheckState
        self.diet.dietNameEdit.setText("Groente")
        self.diet.permanentCheckBox.setCheckState(CheckState.Checked)
        self.diet.update_view()
        self.assertTrue(hasattr(self.diet, "diet_view"),
                        "No header on diet")
        self.assertEqual(self.diet.diet_view.diet_name,
                         self.diet.dietNameEdit.text(),
                         "Diet name not filled")
        self.assertTrue(self.diet.diet_view.permanent_diet,
                        "Diet not permanent")

    def test_update_dates_if_not_permanent(self):
        """ A non-permanent diet should update dates  """

        CheckState = Qt.CheckState
        self.diet.show()
        self.diet.dietNameEdit.setFocus()
        self.diet.dietNameEdit.setText("Arretjes cake")
        self.diet.permanentCheckBox.setFocus()
        self.diet.permanentCheckBox.setCheckState(CheckState.Unchecked)
        self.diet.startDateEdit.setFocus()
        self.diet.startDateEdit.setDate(date.today())
        self.diet.endDateEdit.setFocus()
        self.diet.endDateEdit.setDate(date.today() + timedelta(days=3))
        self.diet.dietNameEdit.setFocus()
        # import pdb; pdb.set_trace()
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        self.diet.update_view()
        self.assertEqual(self.diet.diet_view.start_date,
                         self.diet.startDateEdit.date(),
                         "Start date not updated")
        self.assertEqual(self.diet.diet_view.end_date,
                         self.diet.endDateEdit.date(),
                         "End date not updated")
        self.assertIsInstance(self.diet.diet_view.start_date, date,
                              "Start date incorrect type")
        self.assertIsInstance(self.diet.diet_view.end_date, date,
                              "End date incorrect type")

    def test_start_date_must_be_before_end(self):
        """ A diet must end after a start """

        CheckState = Qt.CheckState
        self.diet.dietNameEdit.setText("Groentevrij")
        self.diet.permanentCheckBox.setCheckState(CheckState.Unchecked)
        self.diet.startDateEdit.setDate(date.today())
        with self.assertRaises(ValueError):
            self.diet.endDateEdit.setDate(date.today()
                                          + timedelta(days=-3))
            self.diet.update_view()

    def test_no_start_or_end_date_for_permanent(self):
        """ Start and end date on the view are empty for a permanent diet """

        CheckState = Qt.CheckState
        self.diet.dietNameEdit.setText("Vetarm")
        self.diet.permanentCheckBox.setCheckState(CheckState.Checked)
        self.diet.startDateEdit.setDate(date.today())
        self.diet.endDateEdit.setDate(date.today() + timedelta(days=-3))
        self.diet.update_view()
        self.assertFalse(self.diet.diet_view.start_date,
                         "Start date not None")
        self.assertFalse(self.diet.diet_view.end_date,
                         "End date not None")

    def test_create_diet_from_view(self):
        """ Create a diet from the view """

        CheckState = Qt.CheckState
        self.diet.dietNameEdit.setText("Lactose belast")
        self.diet.permanentCheckBox.setCheckState(CheckState.Unchecked)
        self.diet.startDateEdit.setDate(date.today() + timedelta(days=4))
        self.diet.endDateEdit.setDate(date.today() + timedelta(days=8))
        self.diet.update_view()
        self.diet.update_diet()
        self.assertEqual(self.diet.diet_view.diet_header.diet_name,
                         self.diet.diet_view.diet_name,
                         "Name in diet not set")


@pytest.fixture
def a_view():
    """ Create the original view """

    _full_form = mainwindow.centralWidget()
    _view = DietView(diet_name="Brooddieet",
                     permanent_diet=False,
                     start_date=date.today(),
                     end_date=date.today()+timedelta(days=15))
    yield _view


@pytest.fixture
def an_updated_diet(a_view):
    """ Create the changed view """

    CheckState = Qt.CheckState
    _update_diet = UpdateDiet(a_view)
    _update_diet.permanentCheckBox.setCheckState(CheckState.Unchecked)
    _update_diet.startDateEdit.setDate(a_view.start_date
                                      - timedelta(days=2))
    _update_diet.endDateEdit.setDate(a_view.end_date + timedelta(days=7))
    _update_diet.update_view()
    yield _update_diet


@pytest.mark.usefixtures("a_view", "an_updated_diet")
class TestUpdateDietHeader(unittest.TestCase):

    # @pytest.fixture(autouse=True)
    # def view_and_diet(self, a_view, an_updated_diet):
    #
    #     yield a_view, an_updated_diet

    def setUp(self):

        # self.self.diet_form = mainwindow.centralWidget().DietPagesWidget
        self.full_form = mainwindow.centralWidget()
        self.view = DietView(diet_name="Brooddieet",
                             permanent_diet=False,
                             start_date=date.today(),
                             end_date=date.today()+timedelta(days=15))

    def tearDown(self):

        mainwindow.close()

    def test_fill_header_from_view(self):
        """ Fill the header form from the diet view """

        update_diet = UpdateDiet(self.view)
        self.assertEqual(update_diet.dietNameEdit.text(),
                         self.view.diet_name,
                         "Name not filled")
        self.assertEqual(update_diet.startDateEdit.date(),
                         self.view.start_date,
                         "Start date not filled")
        self.assertEqual(update_diet.permanentCheckBox.isChecked(),
                         self.view.permanent_diet,
                         "Permanent incorrect")

    # def test_fill_change_view(self, view, updated_diet):
    def test_fill_change_view(self):
        """ Change some fields, update the diet view """

        CheckState = Qt.CheckState
        update_diet = UpdateDiet(self.view)
        update_diet.permanentCheckBox.setCheckState(CheckState.Unchecked)
        update_diet.startDateEdit.setDate(self.view.start_date
                                        - timedelta(days=2))
        update_diet.endDateEdit.setDate(self.view.end_date + timedelta(days=7))
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        update_diet.update_view()
        self.assertEqual(self.view.start_date,
                         update_diet.startDateEdit.date(),
                         "Start date not changed")
        # assert a_view.start_date == an_updated_diet.startDateEdit.date(),\
        #     "Start date not changed"
        # assert a_view.end_date == an_updated_diet.endDateEdit.date(),\
        #     "End date not changed"
        self.assertEqual(self.view.end_date,
                         update_diet.endDateEdit.date(),
                         "End date not changed")
        # assert isinstance(a_view.start_date, date),\
        #     "Start date incorrect type"
        self.assertIsInstance(self.view.start_date, date,
                              "Start date incorrect type")
        # assert isinstance(a_view.end_date, date),\
        #     "End date incorrect type"
        self.assertIsInstance(self.view.end_date, date,
                              "End date incorrect type")

    def test_set_permanent_ignores_dates(self):
        """ Setting a diet to permanent should ignore date changes """

        CheckState = Qt.CheckState
        update_diet = UpdateDiet(self.view)
        update_diet.permanentCheckBox.setCheckState(CheckState.Checked)
        update_diet.startDateEdit.setDate(self.view.start_date
                                          + timedelta(days=2))
        update_diet.endDateEdit.setDate(self.view.end_date + timedelta(days=7))
        update_diet.update_view()
        self.assertNotEqual(self.view.start_date,
                            update_diet.startDateEdit.date(),
                            "Start date changed")
        self.assertNotEqual(self.view.end_date,
                            update_diet.endDateEdit.date(),
                            "End date changed")

    def test_start_date_earlier_than_end_date(self):
        """ The start date must be before the end date """

        CheckState = Qt.CheckState
        update_diet = UpdateDiet(self.view)
        update_diet.permanentCheckBox.setCheckState(CheckState.Unchecked)
        update_diet.startDateEdit.setDate(self.view.start_date
                                          + timedelta(days=2))
        with self.assertRaises(ValueError):
            update_diet.endDateEdit.setDate(self.view.start_date)
            update_diet.update_view()

    def test_end_date_can_be_high_date(self):
        """ The end date may be none """

        self.view.end_date = date(9999, 12, 31)
        update_diet = UpdateDiet(self.view)
        self.assertEqual(update_diet.endDateEdit.date(),
                         date(9999, 12, 31),
                         "End date is not high date")


class TestDietLineView(unittest.TestCase):

    def setUp(self):

        self.diet_view = DietView(diet_name="The actual diet",
                                  permanent_diet=False,
                                  start_date=date.today(),
                                  end_date=date.today()+timedelta(days=15))

    def tearDown(self):

        if hasattr(self, "diet_form"):
            self.diet_form.close()
        session.reset()

    def test_create_diet_line_form(self):
        """ Create an diet line for a diet view """

        line = DietLineView(food_name="Cabbage",
                            description="You can eat this as you like",
                            application_type="irregularly",
                            diet_view=self.diet_view)
        self.diet_form = UpdateDietLines(self.diet_view)
        self.assertEqual(line.food_name,
                         self.diet_form.dietLineTable.item(0, 0).text(),
                         "Food name not correctly filled for line")

    def test_more_diet_lines(self):
        """ More than one line is inserted correctly """

        line1 = DietLineView(food_name="Potato",
                             description="You can eat this as you like",
                             application_type="often",
                             diet_view=self.diet_view)
        line2 = DietLineView(food_name="Mushroom",
                             description="You can eat this, when you"
                             " know it is not poisonous",
                             application_type="as you like",
                             diet_view=self.diet_view)
        self.diet_form = UpdateDietLines(self.diet_view)
        self.diet_form.show()
        self.assertEqual(self.diet_form.dietLineTable.rowCount(), 2,
                         "Incorrect number of lines:"
                         + str(self.diet_form.dietLineTable.rowCount()))
        self.assertEqual(self.diet_form.dietLineTable.item(1, 0).text(),
                         line2.food_name,
                         "Text not correct in table")
        self.assertEqual(self.diet_form.dietLineTable.item(0, 0).text(),
                         line1.food_name,
                         "Text not correct in table")

    def test_diet_lines_dialog_name(self):
        """ The diet line dialog should be named after the diet """

        self.diet_form = UpdateDietLines(self.diet_view)
        self.assertTrue(self.diet_form.windowTitle().startswith(self.diet_view.diet_name),
                        "Dialog title not starting with diet name")

    def test_create_line_unselects_previous(self):
        """ If you create a line while one is selected, unselect previous """

        self.diet_changes = UpdateDietLines(self.diet_view)
        row_count = self.diet_changes.dietLineTable.rowCount()
        self.assertEqual(row_count, 0,
                         f"Row count incorrect: {row_count}")
        self.diet_changes.insert_new_line()
        self.assertEqual(row_count, 0,
                         f"Row count incorrect: {row_count}")
        current_selections = self.diet_changes.dietLineTable.selectedRanges()
        self.assertEqual(len(current_selections), 1,
                         f"Wrong no of selections: {len(current_selections)}")
        self.assertEqual(current_selections[0].topRow(),
                         current_selections[0].bottomRow(),
                         "More than one row in selection")
        self.diet_changes.dietLineTable.insertRow(
            self.diet_changes.dietLineTable.rowCount())
        current_selections = self.diet_changes.dietLineTable.selectedRanges()
        self.assertEqual(len(current_selections), 1,
                         f"Wrong no of selections: {len(current_selections)}")
        first_range = self.diet_changes.dietLineTable.selectedRanges()[0]
        self.assertEqual(first_range.bottomRow(),
                         first_range.topRow(),
                         "More than one row in selection")


class TestDietChangeLines(unittest.TestCase):

    def setUp(self):

        self.diet_view = DietView(diet_name="Diet to change",
                                  permanent_diet=True,
                                  start_date=date.today(),
                                  end_date=date.today()+timedelta(days=15))

        self.diet_line1 = DietLineView(food_name="Vet vlees",
                                       application_type="minder dan 3x per "
                                       "week",
                                       description="Vet vlees is niet "
                                       "verboden, maar met is wel af te raden"
                                       " vaak te eten.",
                                       diet_view=self.diet_view)
        self.diet_line2 = DietLineView(food_name="Groente",
                                       application_type="minstens 250 gram "
                                       "dagelijks",
                                       description="Lekker en gezond!",
                                       diet_view=self.diet_view)
        self.update_dialog = UpdateDietLines(self.diet_view)

    def tearDown(self):

        if hasattr(self, "update_dialog"):
            self.update_dialog.close()

    def test_dialog_title_starts_with_diet_name(self):
        """ The update dialog has a title starting with diet name """

        title = self.diet_view.diet_name +\
            self.update_dialog.windowTitle()
        self.assertEqual(title[0:14], self.diet_view.diet_name,
                         "Title does not start with diet name")

    def test_select_line_fills_fields(self):
        """ Selecting a line in the table fills the fields with data """

        the_dialog = self.update_dialog
        range_line_2 = QTableWidgetSelectionRange(1, 0, 1, 1)
        the_dialog.dietLineTable.setRangeSelected(range_line_2, True)
        self.assertEqual(the_dialog.FoodNameEdit.text(),
                         the_dialog.dietLineTable.item(1, 0).text(),
                         "Food name not filled correctly")
        self.assertEqual(self.diet_line2.description,
                         the_dialog.DescriptionEdit.toPlainText(),
                         "Description not filled")

    def test_unselect_line_clears_fields(self):
        """ Unselecting a line in the table clears the fields """

        the_dialog = self.update_dialog
        range_line_2 = QTableWidgetSelectionRange(0, 0, 0, 1)
        the_dialog.dietLineTable.setRangeSelected(range_line_2, True)
        self.assertEqual(the_dialog.FoodNameEdit.text(),
                         the_dialog.dietLineTable.item(0, 0).text(),
                         "Food name not filled correctly")
        the_dialog.dietLineTable.setRangeSelected(range_line_2, False)
        self.assertEqual(the_dialog.FoodNameEdit.text(), "",
                         "Food name not cleared")
        self.assertEqual(the_dialog.DescriptionEdit.toPlainText(), "",
                         "Description not filled")

    def test_updates_to_view(self):
        """ Updates to field application type are passed to view """

        the_dialog = self.update_dialog
        range_line_2 = QTableWidgetSelectionRange(1, 0, 1, 1)
        the_dialog.dietLineTable.setRangeSelected(range_line_2, True)
        the_dialog.ApplicationTypeEdit.setText("dagelijks 250 gram")
        the_dialog.ApplicationTypeEdit.editingFinished.emit()
        the_dialog.dietLineTable.setRangeSelected(range_line_2, False)
        self.assertEqual(self.diet_line2.application_type,
                         "dagelijks 250 gram",
                         "Application type not filled correctly")

    def test_update_view_for_name(self):
        """ Updates to field food name are passed to view """

        the_dialog = self.update_dialog
        range_line_2 = QTableWidgetSelectionRange(1, 0, 1, 1)
        the_dialog.dietLineTable.setRangeSelected(range_line_2, True)
        the_dialog.FoodNameEdit.setText("Zaden en knollen")
        the_dialog.FoodNameEdit.editingFinished.emit()
        the_dialog.dietLineTable.setRangeSelected(range_line_2, False)
        self.assertEqual(self.diet_line2.food_name,
                         "Zaden en knollen",
                         "Food name not filled correctly")

    def test_update_view_for_description(self):
        """  Updates to field description are passed to the view """

        the_dialog = self.update_dialog
        # print("DescriptionEdit heeft type", type(the_dialog.DescriptionEdit))
        range_line_2 = QTableWidgetSelectionRange(1, 0, 1, 1)
        the_dialog.dietLineTable.setRangeSelected(range_line_2, True)
        the_dialog.show()
        the_dialog.DescriptionEdit.setFocus()
        the_dialog.DescriptionEdit.setPlainText("Dit is de nieuwe tekst")
        the_dialog.ApplicationTypeEdit.setFocus()
        the_dialog.dietLineTable.setRangeSelected(range_line_2, False)
        the_dialog.close()
        self.assertEqual(self.diet_line2.description,
                         "Dit is de nieuwe tekst",
                         "Description not filled correctly")

    def test_new_diet_line_inserts_row(self):
        """ Inserting a new row makes it appear in the table """

        the_dialog = self.update_dialog
        old_row_count = the_dialog.dietLineTable.rowCount()
        the_dialog.insert_new_line()
        self.assertEqual(the_dialog.dietLineTable.rowCount(),
                         old_row_count + 1,
                         "No row added to table")

    def test_adding_line_clears_inputs(self):
        """ Inserting a new diet line empties the input fields """

        the_dialog = self.update_dialog
        range_line_2 = QTableWidgetSelectionRange(1, 0, 1, 1)
        the_dialog.dietLineTable.setRangeSelected(range_line_2, True)
        # Make false positives less likely
        self.assertNotEqual(the_dialog.FoodNameEdit.text(),
                            "",
                            "Food name empty")
        the_dialog.insert_new_line()
        self.assertEqual(the_dialog.FoodNameEdit.text(),
                         "",
                         "Food name not empty")

    def test_each_line_unique_name(self):
        """ Each line in the test table must have a different food name """

        the_dialog = self.update_dialog
        self.assertNotEqual(the_dialog.dietLineTable.item(0, 0).text(),
                            the_dialog.dietLineTable.item(1, 0).text(),
                            "Row names equal!")

    def test_new_line_selected(self):
        """ A line just added is selected """

        the_dialog = self.update_dialog
        the_dialog.insert_new_line()
        self.assertIn(the_dialog.dietLineTable.item(
                          the_dialog.dietLineTable.rowCount() - 1, 0),
                      the_dialog.dietLineTable.selectedItems(),
                      "Food name edit not selected")


class TestDietHeaderWidgetList(unittest.TestCase):

    def setUp(self):

        self.patient1 = Patient(surname="Hakkebaart",
                                initials="J.F.Q.",
                                birthdate=date(1987, 6, 12),
                                sex="F")
        self.patient1_view = PatientView.from_patient(self.patient1)
        self.diet1 = DietHeader(diet_name="Glutenvrij",
                                permanent_diet=False,
                                start_date=date.today() - timedelta(days=250),
                                end_date=None,
                                patient=self.patient1)
        self.diet1_view = DietView.create_from_diet(self.diet1)
        self.dietline1_1 = DietLines(food_name="Brood",
                                     application_type="Nooit",
                                     description="Brood is gemaakt van "
                                     "tarwe, daar zit gluten in. "
                                     "Glutenvrij brood is geen brood, maar "
                                     "wel een vervanger",
                                     diet=self.diet1)
        self.dietline1_2 = DietLines(food_name="Pasta",
                                     application_type="Let op",
                                     description="De meeste pasta is gemaakt"
                                     " met tarwe, daar zit gluten in.",
                                     diet=self.diet1)

        self.diet2 = DietHeader(diet_name="Groente",
                                permanent_diet=False,
                                start_date=date.today() - timedelta(days=210),
                                end_date=None,
                                patient=self.patient1)
        self.diet2_view = DietView.create_from_diet(self.diet2)
        self.dietline2_1 = DietLines(food_name="Runderworst",
                                     application_type="Nooit",
                                     description="Runderworst is geen "
                                     "groente ",
                                     diet=self.diet2)
        self.dietline2_2 = DietLines(food_name="Pasta",
                                     application_type="Let op",
                                     description="De meeste pasta is gemaakt"
                                     " met tarwe, ook al geen groente",
                                     diet=self.diet2)
        self.patient2 = Patient(surname="Caronnier",
                                initials="C.P.",
                                birthdate=date(1981,4, 1),
                                sex="M")
        self.patient2_view = PatientView.from_patient(self.patient2)
        mainwindow.set_new_current_patient(self.patient1_view)
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)

    def tearDown(self):

        contents = mainwindow.centralWidget().dietScrollWidgetContents
        for child in reversed(contents.children()):
            if type(child) in [UpdateDiet, CreateDiet]:
                mainwindow.centralWidget().verticalLayout.removeWidget(child)
                # child.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, on=True)
                # child.close()
                child.setParent(None)
        app.processEvents(QEventLoop. ProcessEventsFlag.AllEvents, 500)
        # import pdb; pdb.set_trace()
        session.reset()

    def test_create_diet_tabs(self):
        """ Create a diet tab for a patient """

        self.diet_tab = DietListWidget(self.patient1_view)
        contents = mainwindow.centralWidget().dietScrollWidgetContents
        mainwindow.show()
        diet_views_from_interface = []
        for child in contents.children():
            if isinstance(child, UpdateDiet):
                diet_views_from_interface.append(child.diet_view)
        self.assertIn(self.diet1_view,
                      diet_views_from_interface,
                      "diet1_view not in group")
        self.assertIn(self.diet2_view,
                      diet_views_from_interface,
                      "diet2_view not in group")

    def test_open_line_dialog(self):
        """ Open the update lines dialog from a widget """

        self.diet_tab = DietListWidget(self.patient1_view)
        contents = mainwindow.centralWidget().dietScrollWidgetContents
        mainwindow.show()
        diet_widgets_from_interface = []
        for child in contents.children():
            if isinstance(child, UpdateDiet):
                diet_widgets_from_interface.append(child)
        view0 = diet_widgets_from_interface[0]
        view0.changeLinesButton.click()
        self.assertIn(view0.lines_dialog, view0.children())

    def test_line_dialog_filled_correctly(self):
        """ The line dialog must be filled correctly

        WARNING: This test works only because of the inclusion of
        using pdb.set_trace(). Type "c" to complete the test.

        Remove the hash from the unittest.skip to skip the test when running
        without user input.
        """

        # self.diet_tab = DietListWidget(self.patient1_view)
        mainwindow.set_new_current_patient(self.patient1_view)
        contents = mainwindow.centralWidget().dietScrollWidgetContents
        mainwindow.show()
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        diet_widgets_from_interface = contents.children()
        working_copy = list(enumerate(diet_widgets_from_interface))
        working_copy.reverse()
        for nr, widget in working_copy:
            if not (isinstance(widget, UpdateDiet) or isinstance(widget, CreateDiet)):
                diet_widgets_from_interface.pop(nr)
        self.assertEqual(len(diet_widgets_from_interface), 2,
                         "Minder of meer dan 2 widgets")
        self.assertIsInstance(diet_widgets_from_interface[0], UpdateDiet,
                              "Incorrect type:" +
                              str(diet_widgets_from_interface[0]))
        view0 = diet_widgets_from_interface[0]
        view0.changeLinesButton.click()
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        range_line = QTableWidgetSelectionRange(1, 0, 1, 1)
        view0.lines_dialog.dietLineTable.setRangeSelected(range_line, True)
        self.assertIn(view0.lines_dialog.DescriptionEdit.toPlainText(),
                      [self.dietline1_1.description,
                       self.dietline1_2.description,
                       self.dietline2_2.description,
                       self.dietline2_1.description],
                      "Description not from lines")

    def test_remove_no_diet_line(self):
        """ If we have a diet, the no diet nmessage and button is removed """

        self.diet_tab = DietListWidget(self.patient1_view)
        contents = mainwindow.centralWidget().dietScrollWidgetContents
        for child in contents.children():
            if child.objectName() == "noDietLabel":
                self.assertFalse(child.isVisible(),
                                 "The No diet message is in interface")
            if child.objectName() == "add1stDietButton":
                self.assertFalse(child.isVisible(),
                                 "The new button is visible")

    def test_add_a_diet(self):
        """ Add a new diet to the list """

        self.diet_tab = DietListWidget(self.patient1_view)
        self.diet3 = DietHeader(diet_name="Dieet 3",
                                permanent_diet=False,
                                start_date=date.today() - timedelta(days=250),
                                end_date=None,
                                patient=self.patient1)
        contents = mainwindow.centralWidget().dietScrollWidgetContents
        self.diet_tab.add_diet(DietView.create_from_diet(self.diet3))
        # print("Tab is", self.diet_tab, ", afhankelijken", contents.children())
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        diet_views_from_interface = []
        for child in contents.children():
            if isinstance(child, CreateDiet):
                diet_views_from_interface.append(child.diet_view)
        self.assertEqual(len(diet_views_from_interface),
                         1,
                         "diet not added to interface")

    # @unittest.skip
    def test_new_button_inserts_create_diet(self):
        """ Clicking the new item button inserts a diet """

        self.diet_tab = DietListWidget(self.patient1_view)
        form_handler = mainwindow.centralWidget()
        contents = form_handler.dietScrollWidgetContents
        mainwindow.show()
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        diet_views_found = []
        for child in contents.children():
            if isinstance(child, CreateDiet):
                # print("Before: Create diet for", child.diet_view)
                diet_views_found.append(child.diet_view)
            if isinstance(child, UpdateDiet):
                # print("Before: Update diet for", child.diet_view)
                diet_views_found.append(child.diet_view)
        number_of_headers = len(diet_views_found)
        lookForClick = QSignalSpy(form_handler.newItemButton_2.clicked)
        form_handler.newItemButton_2.click()
        # print("Before events:", form_handler.dietScrollWidgetContents.children())
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        # print("After events:", form_handler.dietScrollWidgetContents.children())
        diet_views_found = []
        for child in contents.children():
            if isinstance(child, CreateDiet):
                # print("After: Create diet for", child.diet_view)
                diet_views_found.append(child.diet_view)
            if isinstance(child, UpdateDiet):
                # print("After: Update diet for", child.diet_view)
                diet_views_found.append(child.diet_view)
        print(lookForClick.__len__())
        del lookForClick
        # import pdb; pdb.set_trace()
        self.assertEqual(len(diet_views_found),
                         number_of_headers + 1,
                         "No/Too many diet header(s) added")

    def test_change_patient_changes_diets(self):
        """ Changing the patient should change the diet in the UI """

        # import pdb; pdb.set_trace()
        mainwindow.set_new_current_patient(self.patient1_view)
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        form_handler = mainwindow.centralWidget()
        contents = form_handler.dietScrollWidgetContents
        patient2 = Patient(surname="IJsselen",
                           initials="P.N.",
                           birthdate=date(1977, 9, 11),
                           sex="F")
        diet3 = DietHeader(diet_name="Zonder kaas",
                           permanent_diet=False,
                           start_date=date.today() - timedelta(days=25),
                           end_date=None,
                           patient=patient2)
        mainwindow.set_new_current_patient(PatientView.from_patient(patient2))
        # import pdb; pdb.set_trace()
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        diet_names = []
        for child in contents.children():
            if type(child) in (CreateDiet, UpdateDiet):
                diet_names.append(child.diet_view.diet_name)
        self.assertNotIn(self.diet1_view.diet_name, diet_names,
                         "Patient 1 diet in widgets")
        self.assertIn(diet3.diet_name, diet_names,
                      "Patient 2 diet not in widgets")

    def test_add_diet_changes_list(self):
        """ Adding diet changes list content """

        diet_tab = DietListWidget(self.patient1_view)
        mainwindow.set_new_current_patient(self.patient1_view)
        contents = mainwindow.centralWidget().dietScrollWidgetContents
        diet_views_found = []
        for child in contents.children():
            if isinstance(child, CreateDiet):
                diet_views_found.append(child.diet_view)
            if isinstance(child, UpdateDiet):
                diet_views_found.append(child.diet_view)
        before_count = len(diet_views_found)
        diet_new = DietHeader(diet_name="Kool dieet",
                                permanent_diet=False,
                                start_date=date.today() - timedelta(days=20),
                                end_date=date.today() + timedelta(days=31),
                                patient=self.patient1)
        diet_new_view = DietView.create_from_diet(diet_new)
        # import pdb; pdb.set_trace()
        diet_tab.add_diet(diet_new_view)
        diet_views_found = []
        for child in contents.children():
            if isinstance(child, CreateDiet):
                diet_views_found.append(child.diet_view)
            if isinstance(child, UpdateDiet):
                diet_views_found.append(child.diet_view)
        after_count = len(diet_views_found)
        self.assertEqual(before_count, after_count - 1,
                         "Difference not 1 widget")

    def test_add_first_diet(self):
        """ Add a first diet for a patient """

        mainwindow.set_new_current_patient(PatientView.from_patient(self.patient2))
        diet_new = DietHeader(diet_name="Yoghurt verboden!",
                                permanent_diet=False,
                                start_date=date.today() - timedelta(days=3),
                                end_date=date.today() + timedelta(days=265),
                                patient=self.patient2)
        diet_new_view = DietView.create_from_diet(diet_new)
        create_diet = CreateDiet(diet_new_view)
        mainwindow.centralWidget().verticalLayout_2.addWidget(create_diet)
        # import pdb; pdb.set_trace()
        contents = mainwindow.centralWidget().dietScrollWidgetContents
        diet_views_found = []
        for child in contents.children():
            if isinstance(child, CreateDiet):
                diet_views_found.append(child.diet_view)
            if isinstance(child, UpdateDiet):
                diet_views_found.append(child.diet_view)
        self.assertEqual(len(diet_views_found), 1, "More/less than one found")

    def test_click_new_button_adds_diet(self):
        """ Clicking the new button adds a diet header """

        form = mainwindow.centralWidget()
        len_before = len(form.dietScrollWidgetContents.children())
        lookForClick = QSignalSpy(form.newItemButton_2.clicked)
        # lookForClick.spy(form.newItemButton_2.clicked)
        form.newItemButton_2.click()
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        # print(lookForClick.__len__())
        del lookForClick
        self.assertEqual(len(form.dietScrollWidgetContents.children()),
                         len_before + 1,
                         "Added no or more than 1 diet(s)")

    def test_create_diet_list_on_patient_view(self):
        """ A diet list is created after setting current patient

        This test is skipped because it does not work with pytest.
        It does work though with unittest or whn excuted on
        its own.
        """

        mainwindow.set_new_current_patient(self.patient1_view)
        self.assertTrue(hasattr(app.current_patient_view,
                                "diet_list"),
                                "No diet list on patient")

    @unittest.skip
    def test_create_diet_list_on_patient_change(self):
        """ A diet list is changed after changing patient """

        mainwindow.set_new_current_patient(self.patient2_view)
        mainwindow.show()
        mainwindow.set_new_current_patient(self.patient1_view)
        self.assertTrue(hasattr(app.current_patient_view,
                                "diet_list"),
                                "No diet list on patient")
        diet_list = app.current_patient_view.diet_list
        self.assertTrue(diet_list.get_diet("Groente"),
                        "Diet not retrieved")
        with self.assertRaises(ValueError):
            diet_list.get_diet("Invalid")

class TestSaveDietChanges(unittest.TestCase):

    def setUp(self):
        self.patient1 = Patient(surname="Kandeleer",
                                initials="Q.I.",
                                birthdate=date(1984, 7, 1),
                                sex="F")
        self.patient1_view = PatientView.from_patient(self.patient1)
        self.diet1 = DietHeader(diet_name="Vetarm",
                                permanent_diet=False,
                                start_date=date.today() - timedelta(days=210),
                                end_date=None,
                                patient=self.patient1)
        self.diet1_view = DietView.create_from_diet(self.diet1)
        self.dietline1_1 = DietLines(food_name="Spek",
                                     application_type="Nooit",
                                     description="Vet, vet vet!",
                                     diet=self.diet1)
        self.dietline1_2 = DietLines(food_name="Salade",
                                     application_type="Let op",
                                     description="In salades zit vaak dreesing met mayonaise en olie. Met mate!",
                                     diet=self.diet1)

        self.diet2 = DietHeader(diet_name="Groente",
                                permanent_diet=True,
                                start_date=None,
                                end_date=None,
                                patient=self.patient1)
        self.diet2_view = DietView.create_from_diet(self.diet2)
        self.dietline2_1 = DietLines(food_name="Andijvie",
                                     application_type="Regelmatig",
                                     description="Gezond en lekker",
                                     diet=self.diet2)
        self.dietline2_2 = DietLines(food_name="Pasta",
                                     application_type="Let op",
                                     description="Doe er vooral veel "
                                     "groente in. Lekker en gezond.",
                                     diet=self.diet2)
        self.patient2 = Patient(surname="Van de Kasteele",
                                initials="I.P.",
                                birthdate=date(1971, 10, 14),
                                sex="M")
        self.patient2_view = PatientView.from_patient(self.patient2)
        mainwindow.set_new_current_patient(self.patient1_view)
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        session.flush()

    def tearDown(self):

        contents = mainwindow.centralWidget().dietScrollWidgetContents
        for child in reversed(contents.children()):
            if type(child) in [UpdateDiet, CreateDiet]:
                mainwindow.centralWidget().verticalLayout.removeWidget(child)
                child.setParent(None)
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        session.reset()
        cr.Base.metadata.drop_all(cr.engine)
        cr.Base.metadata.create_all(cr.engine)

    def test_change_diet_is_saved(self):
        """ Change to a diets view gets saved """

        diet_tab = mainwindow.centralWidget()
        diet_tab.patientData.setCurrentWidget(diet_tab.dieetTab)
        diet_list = diet_tab.dietScrollWidgetContents.children()
        diet_list[1].dietNameEdit.setText("Nieuwe naam") # diet_list[0] is layout
        diet_list_maint.diet_list.update_diets()
        diet_list = diet_tab.dietScrollWidgetContents.children()
        new_name = diet_list[1].diet_view.diet_name
        self.assertEqual(new_name, "Nieuwe naam",
                         "Name not saved: " + new_name)
        db_name = diet_list[1].diet_view.diet_header.diet_name
        self.assertEqual(str(db_name), "Nieuwe naam",
                         "New name not arrived in db record: "
                         + str(db_name))

    def test_empty_diet_not_saved(self):
        """ A diet with only default values is not saved """

        diet_tab = mainwindow.centralWidget()
        diet_tab.patientData.setCurrentWidget(diet_tab.dieetTab)
        diet_tab.newItemButton_2.click()
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 500)
        diet_list_maint.diet_list.update_diets()
        number_of_empty_views = 0
        for child in diet_tab.dietScrollWidgetContents.children():
            if (not type(child) in (UpdateDiet, CreateDiet)):
                continue
            empty_view = ((child.diet_view.diet_name == "")
                          and (child.diet_view.permanent_diet is False)
                          and (child.diet_view.start_date == date(1900, 1, 1))
                          # and (child.diet_view.start_date == None)
                          and (child.diet_view.end_date == None))
            if empty_view:
                number_of_empty_views += 1
                the_empty_view = child.diet_view
                # print(child.diet_view)
        self.assertEqual(number_of_empty_views,
                         1,
                         "There is too many/little empty views in the list")
        self.assertIsNone(the_empty_view.diet_header,
                          "The diet is" + str(the_empty_view.diet_header))

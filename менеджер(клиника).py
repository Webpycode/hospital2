import cx_Oracle
import os
import flet as ft
from flet import (
    View, Page, AppBar, ElevatedButton, Text, TextField,
    RouteChangeEvent, ViewPopEvent, CrossAxisAlignment, MainAxisAlignment,
    Row, Container, margin, ListView, DataColumn, DataCell, DataRow, DataTable, Column
)

# Данные для авторизации
original_login = '1234'
original_parol = '1234'

# Настройки подключения к Oracle
ORA_USER = "study"
ORA_PASS = "1234"
DSN = os.environ.get("PYTHON_CONNECT_STRING", "localhost/orcl")

def oraConnect(ORA_USER, ORA_PASS, DSN):
    try:
        connection = cx_Oracle.connect(user=ORA_USER, password=ORA_PASS, dsn=DSN, mode=cx_Oracle.SYSDBA)
    except Exception as err:
        print(err)
        raise
    return connection

connection = oraConnect(ORA_USER, ORA_PASS, DSN)
cursor = connection.cursor()
selected_subject_id = None  # Для хранения выбранного ID

def main(page: Page) -> None:
    global selected_subject_id
    page.title = 'Health Clinic'
    page.window_width = 800
    page.window_height = 600
    original_rows = []

    class AppointmentManager:
        def __init__(self):
            self.selected_date = None
            self.selected_time = None
            self.selected_hours = None
            self.selected_minutes = None

            # Контейнер с кнопками
            self.button_container = Row(
                controls=[
                    ElevatedButton(
                        text="Удалить запись",
                        on_click=self.delete_appointment,
                        disabled=True  # Изначально неактивна
                    ),
                    ElevatedButton(
                        text="Добавить запись",
                        on_click=self.show_datetime_dialog,
                        disabled=True  # Изначально неактивна
                    )
                ],
                alignment=MainAxisAlignment.START,
                spacing=10
            )

        def update_button_states(self):
            has_selected_patient = selected_subject_id is not None
            self.button_container.controls[0].disabled = not has_selected_patient
            self.button_container.controls[1].disabled = not has_selected_patient
            page.update()

        def delete_appointment(self, e):
            if not selected_subject_id:
                show_message("Пожалуйста, выберите пациента")
                return
            try:
                cursor.execute(
                    "SELECT ZAPIS FROM study.client_base WHERE SUBJECT_ID = :1",
                    (selected_subject_id,)
                )
                result = cursor.fetchone()
                if result[0] is None:
                    show_message("У выбранного пациента нет записи")
                else:
                    cursor.execute(
                        "UPDATE study.client_base SET ZAPIS = NULL WHERE SUBJECT_ID = :1",
                        (selected_subject_id,)
                    )
                    connection.commit()
                    refresh_records_table()
                    show_message("Запись успешно удалена")
            except Exception as err:
                show_message(f"Ошибка при удалении записи: {str(err)}")

        def show_datetime_dialog(self, e):
            page.go('/Добавить запись')
            #диалоговое окно
            datetime_picker, self.date_field, self.hours_dropdown, self.minutes_dropdown = create_datetime_picker()
            self.datetime_dialog = ft.AlertDialog(
                title=Text("Выбор даты и времени"),
                content=datetime_picker,
                actions=[
                    ft.TextButton("Отмена", on_click=lambda _: self.datetime_dialog.close()),
                    ft.TextButton("Подтвердить", on_click=self.confirm_appointment)
                ]
            )
            page.dialog = self.datetime_dialog
            self.datetime_dialog.open = True
            page.update()

        def handle_date_selected(self, e):
            self.selected_date = self.date_picker.value.strftime('%Y-%m-%d')

        def handle_hours_selected(self, e):
            self.selected_hours = self.hours_dropdown.value

        def handle_minutes_selected(self, e):
            self.selected_minutes = self.minutes_dropdown.value

        def confirm_appointment(self, e):
            try:
                #значения из полей
                selected_date = self.date_field.value
                selected_hours = self.hours_dropdown.value
                selected_minutes = self.minutes_dropdown.value

                if not all([selected_date, selected_hours, selected_minutes]):
                    show_message("Пожалуйста, заполните все поля")
                    return

                #дату и время для записи
                appointment_datetime = f"{selected_date} {selected_hours}:{selected_minutes}:00"

                #проверки
                cursor.execute(
                    "SELECT ZAPIS FROM study.client_base WHERE SUBJECT_ID = :1",
                    (selected_subject_id,)
                )
                if cursor.fetchone()[0]:
                    show_message("У выбранного пациента уже есть запись")
                    return
                cursor.execute(
                    "SELECT ID FROM study.client_base WHERE ZAPIS = :1",
                    (appointment_datetime,)
                )
                if cursor.fetchone():
                    show_message("Это время уже занято другим пациентом")
                    return

                #запись создана
                cursor.execute(
                    "UPDATE study.client_base SET ZAPIS = :1 WHERE SUBJECT_ID = :2",
                    (appointment_datetime, selected_subject_id)
                )
                connection.commit()
                refresh_records_table()
                show_message("Запись успешно добавлена")
                self.datetime_dialog.close()  # Закрываем диалоговое окно
            except Exception as err:
                show_message(f"Ошибка при создании записи: {str(err)}")

    def create_datetime_picker():
        #дата и время
        date_field = TextField(label="Дата (YYYY-MM-DD)", width=150)
        hours_dropdown = ft.Dropdown(
            label="Часы",
            options=[ft.dropdown.Option(str(i).zfill(2)) for i in range(9, 18)],
            width=80
        )
        minutes_dropdown = ft.Dropdown(
            label="Минуты",
            options=[ft.dropdown.Option(str(i).zfill(2)) for i in range(0, 60, 15)],
            width=80
        )

        return Column(
            controls=[
                date_field,
                Row(
                    controls=[hours_dropdown, minutes_dropdown],
                    spacing=10
                )
            ],
            spacing=10
        ), date_field, hours_dropdown, minutes_dropdown
    # поля ввода
    LASTNAME_TF = TextField(label="Фамилия")
    FIRSTNAME_TF = TextField(label="Имя")
    MIDDLENAME_TF = TextField(label="Отчество")
    DATEOFBIRTH_TF = TextField(label="Дата рождения (в формате YYYY-MM-DD)")
    INN_TF = TextField(label="ИНН")
    SNILS_TF = TextField(label="СНИЛС")
    login = TextField(label="Логин")
    parol = TextField(label="Пароль", password=True)
    output_message = Text("", color="red", size=16)

    #функции
    def button_clicked(e):
        try:
            cursor.execute("SELECT NVL(MAX(subject_id), 0) FROM study.client_base")
            max_id = cursor.fetchone()[0]
            new_id = max_id + 1
            cursor.callproc("study.INSERTDATA", [
                new_id,
                LASTNAME_TF.value,
                FIRSTNAME_TF.value,
                MIDDLENAME_TF.value,
                DATEOFBIRTH_TF.value,
                INN_TF.value,
                SNILS_TF.value
            ])
            connection.commit()
            refresh_table()
            LASTNAME_TF.value = ''
            FIRSTNAME_TF.value = ''
            MIDDLENAME_TF.value = ''
            DATEOFBIRTH_TF.value = ''
            INN_TF.value = ''
            SNILS_TF.value = ''
            output_message.value = f"Пациент добавлен с ID {new_id}"
        except Exception as err:
            output_message.value = f"Ошибка при добавлении: {err}"
        finally:
            page.update()

    def button_clicked2(e):
        global selected_subject_id
        if not selected_subject_id:
            output_message.value = "Выберите пациента из таблицы"
            page.update()
            return
        try:
            cursor.execute("DELETE FROM study.client_base WHERE subject_id = :id", id=selected_subject_id)
            connection.commit()
            selected_subject_id = None
            refresh_table()
            output_message.value = "Пациент удален"
        except Exception as err:
            output_message.value = f"Ошибка при удалении: {err}"
        finally:
            page.update()

    def check_login():
        login_value = login.value.strip()
        parol_value = parol.value.strip()
        if login_value == original_login and parol_value == original_parol:
            page.go('/Меню')
        else:
            output_message.value = "Неверный логин или пароль"
            page.update()

    def select_row(subject_id):
        global selected_subject_id
        selected_subject_id = subject_id
        output_message.value = f"Выбран пациент с ID {subject_id}"

        #состояние кнопок обновляется
        appointment_manager.update_button_states()
        page.update()

    def refresh_table():
        cursor.execute("SELECT SUBJECT_ID, FAMILIYA, IMYA, OTCHESTVO, DATEROZHDENIYA, INN, SNILS FROM study.client_base")
        rows = cursor.fetchall()
        update_table(rows)

    def update_table(rows):
        datatable.rows.clear()
        for row in rows:
            datatable.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(row[0]))),
                        ft.DataCell(ft.Text(row[1] if row[1] else "")),
                        ft.DataCell(ft.Text(row[2] if row[2] else "")),
                        ft.DataCell(ft.Text(row[3] if row[3] else "")),
                        ft.DataCell(ft.Text(str(row[4])) if row[4] else ft.DataCell(ft.Text(""))),
                        ft.DataCell(ft.Text(row[5] if row[5] else "")),
                        ft.DataCell(ft.Text(row[6] if row[6] else "")),
                    ],
                    selected=(selected_subject_id == row[0]),
                    on_select_changed=lambda _, sid=row[0]: select_row(sid)
                )
            )
        page.update()

    def filter_table(e):
        id_filter = id_field.value.strip().lower()
        fam_filter = fam_field.value.strip().lower()
        imja_filter = imja_field.value.strip().lower()
        otch_filter = otch_field.value.strip().lower()
        date_filter = date_field.value.strip().lower()
        inn_filter = inn_field.value.strip().lower()
        snils_filter = snils_field.value.strip().lower()
        filtered_rows = []
        for row in original_rows:
            if (
                (not id_filter or str(row[0]).lower().startswith(id_filter)) and
                (not fam_filter or (row[1] or "").lower().startswith(fam_filter)) and
                (not imja_filter or (row[2] or "").lower().startswith(imja_filter)) and
                (not otch_filter or (row[3] or "").lower().startswith(otch_filter)) and
                (not date_filter or str(row[4]).lower().startswith(date_filter)) and
                (not inn_filter or (row[5] or "").lower().startswith(inn_filter)) and
                (not snils_filter or (row[6] or "").lower().startswith(snils_filter))
            ):
                filtered_rows.append(row)
        update_table(filtered_rows)

    def reset_filters(e):
        id_field.value = ""
        fam_field.value = ""
        imja_field.value = ""
        otch_field.value = ""
        date_field.value = ""
        inn_field.value = ""
        snils_field.value = ""
        refresh_table()

    #фильтры
    id_field = TextField(label="ID", width=80, on_change=filter_table)
    fam_field = TextField(label="Фамилия", width=120, on_change=filter_table)
    imja_field = TextField(label="Имя", width=120, on_change=filter_table)
    otch_field = TextField(label="Отчество", width=120, on_change=filter_table)
    date_field = TextField(label="Дата", width=120, on_change=filter_table)
    inn_field = TextField(label="ИНН", width=120, on_change=filter_table)
    snils_field = TextField(label="СНИЛС", width=120, on_change=filter_table)
    filter_controls = Row(
        controls=[
            id_field, fam_field, imja_field, otch_field, date_field, inn_field, snils_field,
            ElevatedButton(text="Сброс", on_click=reset_filters)
        ],
        wrap=True,
        alignment=MainAxisAlignment.START
    )

    #таблица пациентов
    datatable = DataTable(
        columns=[
            DataColumn(Text("ID")),
            DataColumn(Text("Фамилия")),
            DataColumn(Text("Имя")),
            DataColumn(Text("Отчество")),
            DataColumn(Text("Дата рождения")),
            DataColumn(Text("ИНН")),
            DataColumn(Text("СНИЛС")),
        ],
        rows=[],
        border=ft.border.all(1, "black"),
        horizontal_lines=ft.BorderSide(1, "black"),
        vertical_lines=ft.BorderSide(1, "black"),
        column_spacing=120,
        data_row_max_height=30
    )
    scrollable_table = ListView(
        controls=[datatable],
        expand=True,
        padding=10
    )


    original_records_rows = []

    def refresh_records_table():
        cursor.execute("SELECT SUBJECT_ID, FAMILIYA, IMYA, OTCHESTVO, ZAPIS FROM study.client_base")
        rows = cursor.fetchall()
        original_records_rows.clear()
        original_records_rows.extend(rows)
        update_records_table(rows)

    def update_records_table(rows):
        records_datatable.rows.clear()
        for row in rows:
            records_datatable.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(row[0]))),  # ID
                        ft.DataCell(ft.Text(row[1] if row[1] else "")),
                        ft.DataCell(ft.Text(row[2] if row[2] else "")),
                        ft.DataCell(ft.Text(row[3] if row[3] else "")),
                        ft.DataCell(ft.Text(row[4] if row[4] else "")),
                    ],
                    selected=(selected_subject_id == row[0]),
                    on_select_changed=lambda _, sid=row[0]: select_row(sid)
                )
            )
        page.update()

    def filter_records_table(e):
        id_filter = id_field_records.value.strip().lower()
        fam_filter = fam_field_records.value.strip().lower()
        imja_filter = imja_field_records.value.strip().lower()
        otch_filter = otch_field_records.value.strip().lower()
        zapis_filter = zapis_field_records.value.strip().lower()

        filtered_rows = []
        for row in original_records_rows:
            id_value = str(row[0]).strip().lower()
            fam = (str(row[1]) or "").strip().lower()
            imja = (str(row[2]) or "").strip().lower()
            otch = (str(row[3]) or "").strip().lower()
            zapis = (str(row[4]) or "").strip().lower()

            if (
                    (not id_filter or id_value.startswith(id_filter)) and
                    (not fam_filter or fam.startswith(fam_filter)) and
                    (not imja_filter or imja.startswith(imja_filter)) and
                    (not otch_filter or otch.startswith(otch_filter)) and
                    (not zapis_filter or zapis.startswith(zapis_filter))
            ):
                filtered_rows.append(row)
        update_records_table(filtered_rows)

    def reset_records_filters(e):
        id_field_records.value = ""
        fam_field_records.value = ""
        imja_field_records.value = ""
        otch_field_records.value = ""
        zapis_field_records.value = ""
        refresh_records_table()

    appointment_manager = AppointmentManager()
    #для фильтрации
    id_field_records = TextField(label="ID", width=120, on_change=filter_records_table)
    fam_field_records = TextField(label="Фамилия", width=120, on_change=filter_records_table)
    imja_field_records = TextField(label="Имя", width=120, on_change=filter_records_table)
    otch_field_records = TextField(label="Отчество", width=120, on_change=filter_records_table)
    zapis_field_records = TextField(label="Запись", width=120, on_change=filter_records_table)

    records_controls = Column(
        controls=[
            Row(
                controls=[
                    id_field_records,
                    fam_field_records,
                    imja_field_records,
                    otch_field_records,
                    zapis_field_records,
                    ElevatedButton(text="Сброс", on_click=reset_records_filters)
                ],
                wrap=True,
                alignment=MainAxisAlignment.START
            ),
            appointment_manager.button_container
        ],
        spacing=10
    )
    #таблица записи
    records_datatable = DataTable(
        columns=[
            DataColumn(Text("ID")),
            DataColumn(Text("Фамилия")),
            DataColumn(Text("Имя")),
            DataColumn(Text("Отчество")),
            DataColumn(Text("Запись")),
        ],
        rows=[],
        border=ft.border.all(1, "black"),
        horizontal_lines=ft.BorderSide(1, "black"),
        vertical_lines=ft.BorderSide(1, "black"),
        column_spacing=120,
        data_row_max_height=30
    )

    scrollable_records_table = ListView(
        controls=[records_datatable],
        expand=True,
        padding=10
    )
#для отображения сообщения
    def show_message(message: str):
        output_message.value = message
        page.update()

    def handle_appointment_confirmation(self, e):
        try:
            appointment_datetime = f"{self.selected_date} {self.selected_time}"
            cursor.execute(
                "SELECT ZAPIS FROM study.client_base WHERE SUBJECT_ID = :1",
                (selected_subject_id,)
            )
            if cursor.fetchone()[0]:
                show_message("Выбранный пациент уже имеет запись")
                return
            cursor.execute(
                "SELECT ID FROM study.client_base WHERE ZAPIS = :1",
                (appointment_datetime,)
            )
            if cursor.fetchone():
                show_message("Это время уже занято другим пациентом")
                return
            cursor.execute(
                "UPDATE study.client_base SET ZAPIS = :1 WHERE SUBJECT_ID = :2",
                (appointment_datetime, selected_subject_id)
            )
            connection.commit()
            refresh_records_table()
            show_message("Запись успешно добавлена")
        except Exception as err:
            show_message(f"Ошибка при создании записи: {str(err)}")

    def route_change(e: RouteChangeEvent) -> None:
        nonlocal datatable, original_rows
        page.views.clear()
        output_message.value = ""  # очищение сообщения когда переходишь на другую страницу
        if page.route == '/':
            page.views.append(
                View(
                    route='/',
                    controls=[
                        AppBar(title=Text('Вход'), bgcolor='blue'),
                        login,
                        parol,
                        ElevatedButton(text='Войти', on_click=lambda e: check_login()),
                        output_message
                    ],
                    vertical_alignment=MainAxisAlignment.CENTER,
                    horizontal_alignment=CrossAxisAlignment.CENTER
                )
            )
        elif page.route == '/Меню':
            page.window_width = 600
            page.window_height = 400
            page.views.append(
                View(
                    route='/Меню',
                    controls=[
                        AppBar(
                            title=Text('Главное меню'),
                            bgcolor='blue',
                            leading=Container(
                                content=ElevatedButton(
                                    text="Назад",
                                    on_click=lambda _: page.go('/'),
                                    style=ft.ButtonStyle(padding=ft.Padding(5, 2, 5, 2)),
                                ),
                                margin=margin.only(left=1, top=1),
                                width=180,
                                height=20
                            )
                        ),
                        Text("Выберите раздел:", size=20),
                        ElevatedButton(text='Управление пациентами', on_click=lambda _: page.go('/Управление пациентами')),
                        ElevatedButton(text='Управление записями', on_click=lambda _: page.go('/Управление записями')),
                    ],
                    vertical_alignment=MainAxisAlignment.CENTER,
                    horizontal_alignment=CrossAxisAlignment.CENTER
                )
            )
        elif page.route == '/Управление пациентами':
            cursor.execute("SELECT SUBJECT_ID, FAMILIYA, IMYA, OTCHESTVO, DATEROZHDENIYA, INN, SNILS FROM study.client_base")
            original_rows = cursor.fetchall()
            update_table(original_rows)
            page.views.append(
                View(
                    route='/Управление пациентами',
                    controls=[
                        AppBar(
                            title=Text('Управление пациентами'),
                            bgcolor='blue',
                            leading=Container(
                                content=ElevatedButton(
                                    text="Назад",
                                    on_click=lambda _: page.go('/Меню'),
                                    style=ft.ButtonStyle(padding=ft.Padding(5, 2, 5, 2)),
                                ),
                                margin=margin.only(left=1, top=1),
                                width=180,
                                height=20
                            )
                        ),
                        Row(
                            controls=[
                                ElevatedButton(text='Добавить пациента', on_click=lambda _: page.go('/Добавить пользователя')),
                                ElevatedButton(text='Удалить пациента', on_click=button_clicked2),
                            ],
                            alignment=MainAxisAlignment.START
                        ),
                        filter_controls,
                        scrollable_table,
                        output_message
                    ],
                    vertical_alignment=MainAxisAlignment.START,
                    horizontal_alignment=CrossAxisAlignment.START
                )
            )
        elif page.route == '/Добавить пользователя':
            page.views.append(
                View(
                    route='/Добавить пользователя',
                    controls=[
                        AppBar(
                            title=Text('Добавить пациента'),
                            bgcolor='blue',
                            leading=Container(
                                content=ElevatedButton(
                                    text="Назад",
                                    on_click=lambda _: page.go('/Управление пациентами'),
                                    style=ft.ButtonStyle(padding=ft.Padding(5, 2, 5, 2)),
                                ),
                                margin=margin.only(left=1, top=1),
                                width=180,
                                height=20
                            )
                        ),
                        LASTNAME_TF,
                        FIRSTNAME_TF,
                        MIDDLENAME_TF,
                        DATEOFBIRTH_TF,
                        INN_TF,
                        SNILS_TF,
                        ElevatedButton(text="Добавить", on_click=button_clicked),
                        output_message
                    ],
                    vertical_alignment=MainAxisAlignment.START,
                    horizontal_alignment=CrossAxisAlignment.CENTER
                )
            )
        elif page.route == '/Управление записями':
            refresh_records_table()  # Загружаем данные
            page.views.append(
                View(
                    route='/Управление записями',
                    controls=[
                        AppBar(
                            title=Text('Управление записями'),
                            bgcolor='blue',
                            leading=Container(
                                content=ElevatedButton(
                                    text="Назад",
                                    on_click=lambda _: page.go('/Меню'),
                                    style=ft.ButtonStyle(padding=ft.Padding(5, 2, 5, 2)),
                                ),
                                margin=margin.only(left=1, top=1),
                                width=180,
                                height=20
                            )
                        ),
                        records_controls,  # Используем объединенные элементы управления
                        scrollable_records_table,
                        output_message
                    ],
                    vertical_alignment=MainAxisAlignment.START,
                    horizontal_alignment=CrossAxisAlignment.START
                )
            )
            page.update()
        elif page.route == '/Создать запись':
            page.views.append(
                View(
                    route='/Создать запись',
                    controls=[
                        AppBar(title=Text('Создать запись'), bgcolor='blue'),
                        Text("Форма создания записи будет здесь"),
                    ],
                    vertical_alignment=MainAxisAlignment.CENTER,
                    horizontal_alignment=CrossAxisAlignment.CENTER
                )
            )
        elif page.route == '/Удалить запись':
            page.views.append(
                View(
                    route='/Удалить запись',
                    controls=[
                        AppBar(title=Text('Удалить запись'), bgcolor='blue'),
                        Text("Форма удаления записи будет здесь"),
                    ],
                    vertical_alignment=MainAxisAlignment.CENTER,
                    horizontal_alignment=CrossAxisAlignment.CENTER
                )
            )
        elif page.route == '/Добавить запись':
            output_message.value = ""

            # Создаем элементы формы
            date_field = TextField(label="Дата (YYYY-MM-DD)", width=200)
            hours_dropdown = ft.Dropdown(
                label="Часы",
                options=[ft.dropdown.Option(str(i).zfill(2)) for i in range(9, 18)],
                width=100
            )
            minutes_dropdown = ft.Dropdown(
                label="Минуты",
                options=[ft.dropdown.Option(str(i).zfill(2)) for i in range(0, 60, 15)],
                width=100
            )

            def on_submit_click(e):
                if not selected_subject_id:
                    show_message("Пожалуйста, выберите пациента")
                    return

                date_str = date_field.value.strip()
                hour_str = hours_dropdown.value
                minute_str = minutes_dropdown.value

                if not all([date_str, hour_str, minute_str]):
                    show_message("Заполните все поля")
                    return

                try:
                    import datetime
                    selected_time = f"{date_str} {hour_str}:{minute_str}:00"
                    appointment_dt = datetime.datetime.strptime(selected_time, "%Y-%m-%d %H:%M:%S")

                    if appointment_dt < datetime.datetime.now():
                        show_message("Нельзя выбрать прошедшее время")
                        return

                    # для будущего
                    cursor.execute("SELECT SUBJECT_ID FROM study.client_base WHERE ZAPIS = :1", (selected_time,))
                    if cursor.fetchone():
                        show_message("Это время уже занято")
                        return

                    #обновление записи
                    cursor.execute("UPDATE study.client_base SET ZAPIS = :1 WHERE SUBJECT_ID = :2",
                                   (selected_time, selected_subject_id))
                    connection.commit()
                    show_message("Запись успешно создана")
                    page.go('/Управление записями')

                except ValueError:
                    show_message("Неверный формат даты или времени")
                except Exception as err:
                    show_message(f"Ошибка: {str(err)}")

            page.views.append(
                View(
                    route='/Добавить запись',
                    controls=[
                        AppBar(
                            title=Text('Создать запись'),
                            bgcolor='blue',
                            leading=Container(
                                content=ElevatedButton(
                                    text="Назад",
                                    on_click=lambda _: page.go('/Управление записями'),
                                    style=ft.ButtonStyle(padding=ft.Padding(5, 2, 5, 2)),
                                ),
                                margin=margin.only(left=1, top=1),
                                width=180,
                                height=20
                            )
                        ),
                        Text("Выберите дату и время:", size=18),
                        Row(controls=[date_field], alignment=MainAxisAlignment.CENTER),
                        Row(
                            controls=[hours_dropdown, minutes_dropdown],
                            alignment=MainAxisAlignment.CENTER,
                            spacing=10
                        ),
                        ElevatedButton(text="Записать", on_click=on_submit_click),
                        output_message
                    ],
                    vertical_alignment=MainAxisAlignment.START,
                    horizontal_alignment=CrossAxisAlignment.CENTER
                )
            )
        page.update()

    def view_pop(e: ViewPopEvent) -> None:
        page.views.pop()
        top_view: View = page.views[-1]
        page.go(top_view.route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop
    page.go(page.route)

#старт
ft.app(target=main)
cursor.close()
connection.close()
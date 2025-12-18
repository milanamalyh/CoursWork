from Car import Car
from Violation import Violation
from Driver import Driver
import mysql.connector
from mysql.connector import Error
from tkinter import *
from tkinter import messagebox, ttk, filedialog
from datetime import datetime
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import mm
from MyException import (
    ValidationError, EmptyFieldError, InvalidDateError, DateFormatError,
    BirthDateError, CarNumberError, DriverIDError, ProtocolNumberError,
    FullNameError, InvalidCarLetterError, DatabaseError, DuplicateError,
    NotFoundError, Validator, MyException
)
import os
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('gai_register.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

current_edit_windows = []

password_window = Tk()
password_window.geometry('400x250')
password_window.title("Авторизация")

def clicked():
    res = word.get()
    try:
        global con
        con = mysql.connector.connect(user='root', password=res,
                              host='127.0.0.1',
                              database='drivers_db')
        logger.info("Успешное подключение к базе данных")
        password_window.destroy()
    except Exception as e:
        logger.error(f"Ошибка подключения к БД: {str(e)}")
        messagebox.showinfo('Error', 'Incorrect password')

word = Entry(password_window, width = 15, justify = CENTER)
word.pack(pady=10)
word_button = Button(password_window, text = 'Ввод', width=10, height=1, command=clicked)
word_button.pack(pady=10)

password_window.mainloop()

window = Tk() 
window.title("Реестр ГАИ")

cursor = con.cursor()

Drivers = []
cursor.execute("SELECT * FROM drivers")

for driver in (cursor.fetchall()):
    Drivers.append(Driver(driver[1], str(driver[2]), int(driver[0])))

Cars = []
cursor.execute("SELECT * FROM cars")

for car in (cursor.fetchall()):
    Car_el = Car(car[0], car[1], int(car[2]), car[3], str(car[4]))
    for driver in Drivers:
        if driver.get_ID_number() == car[5]: 
            driver.set_car(Car_el) 
    Cars.append(Car_el)

Violations = []
cursor.execute("SELECT * FROM violations")

for violation in (cursor.fetchall()):
    Violation_el = Violation((str(violation[2]))[:10], violation[0], violation[1])
    for driver in Drivers:
        if driver.get_ID_number() == violation[3]: 
            driver.set_violation(Violation_el)
    Violations.append(Violation_el)

logger.info(f"Загружено {len(Drivers)} водителей, {len(Cars)} машин, {len(Violations)} нарушений")

def save_driver(driver_id, fullname, birth_day):
    try:
        formatted_name, validated_birth, validated_id = Validator.validate_driver_data(
            fullname, birth_day, driver_id
        )
        
        cursor = con.cursor()
        sql = "UPDATE drivers SET full_name = %s, date_of_birth = %s WHERE id_number = %s"
        cursor.execute(sql, (formatted_name, validated_birth, validated_id))
        
        if cursor.rowcount == 0:
            raise NotFoundError("Водитель", validated_id)
            
        con.commit()
        
        for driver in Drivers:
            if driver.get_ID_number() == validated_id:
                driver.set_fullname(formatted_name)
                driver.set_birth_day(validated_birth)
                break
        
        logger.info(f"Водитель {validated_id} успешно обновлен")
        return True
        
    except ValidationError as e:
        logger.error(f"Ошибка валидации при сохранении водителя {driver_id}: {str(e)}")
        messagebox.showerror("Ошибка валидации", str(e))
        con.rollback()
        return False
    except NotFoundError as e:
        logger.error(f"Водитель не найден: {driver_id}")
        messagebox.showerror("Ошибка", str(e))
        con.rollback()
        return False
    except Exception as e:
        logger.error(f"Ошибка при сохранении водителя {driver_id}: {str(e)}")
        messagebox.showerror("Ошибка", MyException.handle_database_error(e, "сохранение водителя"))
        con.rollback()
        return False

def delete_driver(driver_id):
    try:
        cursor = con.cursor()
        
        cursor.execute("DELETE FROM cars WHERE drivers_ID_number = %s", (driver_id,))
        cursor.execute("DELETE FROM violations WHERE drivers_ID_number = %s", (driver_id,))
        cursor.execute("DELETE FROM drivers WHERE id_number = %s", (driver_id,))
        
        con.commit()
        
        Drivers[:] = [d for d in Drivers if d.get_ID_number() != driver_id]
        
        logger.info(f"Водитель {driver_id} успешно удален")
        return True
    except Exception as e:
        logger.error(f"Ошибка при удалении водителя {driver_id}: {str(e)}")
        messagebox.showerror("Ошибка", f"Не удалось удалить водителя: {str(e)}")
        con.rollback()
        return False

def update_car(car_number, brand, year, color, last_inspection):
    try:
        validated_number, validated_brand, validated_year, \
        validated_color, validated_inspection = Validator.validate_car_data(
            car_number, brand, year, color, last_inspection
        )
        
        cursor = con.cursor()
        sql = """UPDATE cars SET brand = %s, year = %s, color = %s, 
                 last_inspection = %s WHERE car_number = %s"""
        cursor.execute(sql, (validated_brand, validated_year, validated_color, 
                            validated_inspection, validated_number))
        
        if cursor.rowcount == 0:
            raise NotFoundError("Машина", validated_number)
            
        con.commit()
        
        for car in Cars:
            if car.get_car_number() == validated_number:
                car.set_brand(validated_brand)
                car.set_year(validated_year)
                car.set_color(validated_color)
                car.set_last_inspection(validated_inspection)
                break
        
        logger.info(f"Машина {validated_number} успешно обновлена")
        return True
        
    except ValidationError as e:
        logger.error(f"Ошибка валидации при обновлении машины {car_number}: {str(e)}")
        messagebox.showerror("Ошибка валидации", str(e))
        con.rollback()
        return False
    except NotFoundError as e:
        logger.error(f"Машина не найдена: {car_number}")
        messagebox.showerror("Ошибка", str(e))
        con.rollback()
        return False
    except Exception as e:
        logger.error(f"Ошибка при обновлении машины {car_number}: {str(e)}")
        messagebox.showerror("Ошибка", MyException.handle_database_error(e, "обновление машины"))
        con.rollback()
        return False

def delete_car(car_number, driver_id=None):
    try:
        cursor = con.cursor()
        cursor.execute("DELETE FROM cars WHERE car_number = %s", (car_number,))
        con.commit()

        car_to_remove = None
        for car in Cars:
            if car.get_car_number() == car_number:
                car_to_remove = car
                break
        
        if car_to_remove:
            Cars.remove(car_to_remove)
            
            if driver_id:
                for driver in Drivers:
                    if driver.get_ID_number() == driver_id:
                        driver_cars = driver.get_cars()
                        if car_to_remove in driver_cars:
                            driver_cars.remove(car_to_remove)
                        break
        
        logger.info(f"Машина {car_number} успешно удалена")
        return True
    except Exception as e:
        logger.error(f"Ошибка при удалении машины {car_number}: {str(e)}")
        messagebox.showerror("Ошибка", f"Не удалось удалить машину: {str(e)}")
        con.rollback()
        return False

def update_violation(protocol_number, description, date):
    try:
        validated_protocol, validated_description, validated_date = Validator.validate_violation_data(
            protocol_number, description, date
        )
        
        cursor = con.cursor()
        sql = "UPDATE violations SET description = %s, date = %s WHERE protocol_number = %s"
        cursor.execute(sql, (validated_description, validated_date, validated_protocol))
        
        if cursor.rowcount == 0:
            raise NotFoundError("Нарушение", validated_protocol)
            
        con.commit()
        
        for violation in Violations:
            if violation.get_protocol_number() == validated_protocol:
                violation.set_description(validated_description)
                violation.set_date(validated_date)
                break
        
        logger.info(f"Нарушение {validated_protocol} успешно обновлено")
        return True
        
    except ValidationError as e:
        logger.error(f"Ошибка валидации при обновлении нарушения {protocol_number}: {str(e)}")
        messagebox.showerror("Ошибка валидации", str(e))
        con.rollback()
        return False
    except NotFoundError as e:
        logger.error(f"Нарушение не найдено: {protocol_number}")
        messagebox.showerror("Ошибка", str(e))
        con.rollback()
        return False
    except Exception as e:
        logger.error(f"Ошибка при обновлении нарушения {protocol_number}: {str(e)}")
        messagebox.showerror("Ошибка", MyException.handle_database_error(e, "обновление нарушения"))
        con.rollback()
        return False

def delete_violation(protocol_number, driver_id=None):
    try:
        cursor = con.cursor()
        cursor.execute("DELETE FROM violations WHERE protocol_number = %s", (protocol_number,))
        con.commit()
        
        violation_to_remove = None
        for violation in Violations:
            if violation.get_protocol_number() == protocol_number:
                violation_to_remove = violation
                break
        
        if violation_to_remove:
            Violations.remove(violation_to_remove)
            
            if driver_id:
                for driver in Drivers:
                    if driver.get_ID_number() == driver_id:
                        driver_violations = driver.get_violations()
                        if violation_to_remove in driver_violations:
                            driver_violations.remove(violation_to_remove)
                        break
        
        logger.info(f"Нарушение {protocol_number} успешно удалено")
        return True
    except Exception as e:
        logger.error(f"Ошибка при удалении нарушения {protocol_number}: {str(e)}")
        messagebox.showerror("Ошибка", f"Не удалось удалить нарушение: {str(e)}")
        con.rollback()
        return False

def add_driver(fullname, birth_day, id_number):
    try:
        formatted_name, validated_birth, validated_id = Validator.validate_driver_data(
            fullname, birth_day, id_number
        )
        
        for driver in Drivers:
            if driver.get_ID_number() == validated_id:
                raise DuplicateError("Водитель", validated_id)

        cursor = con.cursor()
        sql = "INSERT INTO drivers (ID_number, full_name, date_of_birth) VALUES (%s, %s, %s)"
        cursor.execute(sql, (validated_id, formatted_name, validated_birth))
        con.commit()
        
        new_driver = Driver(formatted_name, validated_birth, validated_id)
        Drivers.append(new_driver)
        
        logger.info(f"Водитель {validated_id} успешно добавлен")
        return new_driver, True
        
    except ValidationError as e:
        logger.error(f"Ошибка валидации при добавлении водителя {id_number}: {str(e)}")
        messagebox.showerror("Ошибка валидации", str(e))
        con.rollback()
        return None, False
    except DuplicateError as e:
        logger.error(f"Дубликат водителя: {id_number}")
        messagebox.showerror("Ошибка", str(e))
        con.rollback()
        return None, False
    except Exception as e:
        logger.error(f"Ошибка при добавлении водителя {id_number}: {str(e)}")
        messagebox.showerror("Ошибка", MyException.handle_database_error(e, "добавление водителя"))
        con.rollback()
        return None, False

def add_car(car_number, brand, year, color, last_inspection, driver_id):
    try:
        validated_number, validated_brand, validated_year, \
        validated_color, validated_inspection = Validator.validate_car_data(
            car_number, brand, year, color, last_inspection
        )
        
        for car in Cars:
            if car.get_car_number() == validated_number:
                raise DuplicateError("Машина", validated_number)
        
        cursor = con.cursor()
        sql = """INSERT INTO cars (car_number, brand, year, color, 
                 last_inspection, drivers_ID_number) VALUES (%s, %s, %s, %s, %s, %s)"""
        cursor.execute(sql, (validated_number, validated_brand, validated_year, 
                            validated_color, validated_inspection, driver_id))
        con.commit()
        
        new_car = Car(validated_number, validated_brand, validated_year, 
                     validated_color, validated_inspection)
        Cars.append(new_car)
        
        for driver in Drivers:
            if driver.get_ID_number() == driver_id:
                driver.set_car(new_car)
                break
        
        logger.info(f"Машина {validated_number} успешно добавлена")
        return new_car, True
        
    except ValidationError as e:
        logger.error(f"Ошибка валидации при добавлении машины {car_number}: {str(e)}")
        messagebox.showerror("Ошибка валидации", str(e))
        con.rollback()
        return None, False
    except DuplicateError as e:
        logger.error(f"Дубликат машины: {car_number}")
        messagebox.showerror("Ошибка", str(e))
        con.rollback()
        return None, False
    except Exception as e:
        logger.error(f"Ошибка при добавлении машины {car_number}: {str(e)}")
        messagebox.showerror("Ошибка", MyException.handle_database_error(e, "добавление машины"))
        con.rollback()
        return None, False

def add_violation(protocol_number, description, date, driver_id):
    try:
        validated_protocol, validated_description, validated_date = Validator.validate_violation_data(
            protocol_number, description, date
        )
        
        for violation in Violations:
            if violation.get_protocol_number() == validated_protocol:
                raise DuplicateError("Нарушение", validated_protocol)
        
        cursor = con.cursor()
        sql = """INSERT INTO violations (protocol_number, description, date, drivers_ID_number) 
                 VALUES (%s, %s, %s, %s)"""
        cursor.execute(sql, (validated_protocol, validated_description, validated_date, driver_id))
        con.commit()
        
        new_violation = Violation(validated_date, validated_protocol, validated_description)
        Violations.append(new_violation)
        
        for driver in Drivers:
            if driver.get_ID_number() == driver_id:
                driver.set_violation(new_violation)
                break
        
        logger.info(f"Нарушение {validated_protocol} успешно добавлено")
        return new_violation, True
        
    except ValidationError as e:
        logger.error(f"Ошибка валидации при добавлении нарушения {protocol_number}: {str(e)}")
        messagebox.showerror("Ошибка валидации", str(e))
        con.rollback()
        return None, False
    except DuplicateError as e:
        logger.error(f"Дубликат нарушения: {protocol_number}")
        messagebox.showerror("Ошибка", str(e))
        con.rollback()
        return None, False
    except Exception as e:
        logger.error(f"Ошибка при добавлении нарушения {protocol_number}: {str(e)}")
        messagebox.showerror("Ошибка", MyException.handle_database_error(e, "добавление нарушения"))
        con.rollback()
        return None, False

def edit_driver(event):
    region = tree.identify("region", event.x, event.y)
    
    if region == "cell":
        item = tree.focus()
        values = tree.item(item, 'values')
        
        driver_id = int(values[2])
        
        driver = None
        for d in Drivers:
            if d.get_ID_number() == driver_id:
                driver = d
                break
        
        if driver:
            show_driver_edit_window(driver, item)

def show_driver_edit_window(driver, tree_item=None):
    edit_window = Toplevel(window)
    edit_window.geometry('500x500')
    edit_window.title('Редактирование данных водителя')
    edit_window.transient(window)
    edit_window.grab_set()
    
    current_edit_windows.append(edit_window)
    
    def on_close():
        if edit_window in current_edit_windows:
            current_edit_windows.remove(edit_window)
        edit_window.destroy()
        if tree_item:
            update_table_item(tree_item, driver)
    
    edit_window.protocol("WM_DELETE_WINDOW", on_close)

    Label(edit_window, text="Номер удостоверения:").grid(row=0, column=0, padx=10, pady=10, sticky='w')
    Label(edit_window, text=str(driver.get_ID_number())).grid(row=0, column=1, padx=10, pady=10, sticky='w', columnspan=2)
    
    Label(edit_window, text="Фамилия Имя Отчество:").grid(row=1, column=0, padx=10, pady=10, sticky='w')
    entry_name = Entry(edit_window, width=40)
    entry_name.insert(0, driver.get_fullname())
    entry_name.grid(row=1, column=1, padx=10, pady=10, columnspan=2)
    
    Label(edit_window, text="Дата рождения (ГГГГ-ММ-ДД):").grid(row=2, column=0, padx=10, pady=10, sticky='w')
    entry_birth = Entry(edit_window, width=40)
    entry_birth.insert(0, driver.get_birth_day())
    entry_birth.grid(row=2, column=1, padx=10, pady=10, columnspan=2)
    
    Label(edit_window, text="Машины:").grid(row=3, column=0, columnspan=3, padx=10, pady=10, sticky='w')
    
    cars_frame = Frame(edit_window)
    cars_frame.grid(row=4, column=0, columnspan=3, padx=10, pady=5, sticky='nsew')
    
    cars_columns = ('Номер', 'Марка', 'Год', 'Цвет', 'Техосмотр')
    cars_tree = ttk.Treeview(cars_frame, columns=cars_columns, show="headings", height=6)
    
    cars_tree.column('Номер', width=80)
    cars_tree.column('Марка', width=100)
    cars_tree.column('Год', width=60)
    cars_tree.column('Цвет', width=80)
    cars_tree.column('Техосмотр', width=100)
    
    cars_tree.heading('Номер', text='Номер')
    cars_tree.heading('Марка', text='Марка')
    cars_tree.heading('Год', text='Год')
    cars_tree.heading('Цвет', text='Цвет')
    cars_tree.heading('Техосмотр', text='Техосмотр')
    
    car_items = {}
    for car in driver.get_cars():
        item_id = cars_tree.insert('', END, values=(
            car.get_car_number(),
            car.get_brand(),
            car.get_year(),
            car.get_color(),
            car.get_last_inspection()
        ))
        car_items[item_id] = car
    
    cars_tree.pack(side=LEFT, fill=BOTH, expand=True)
    
    cars_scrollbar = ttk.Scrollbar(cars_frame, orient=VERTICAL, command=cars_tree.yview)
    cars_tree.configure(yscrollcommand=cars_scrollbar.set)
    cars_scrollbar.pack(side=RIGHT, fill=Y)
    
    Label(edit_window, text="Нарушения:").grid(row=5, column=0, columnspan=3, padx=10, pady=10, sticky='w')
    
    violations_frame = Frame(edit_window)
    violations_frame.grid(row=6, column=0, columnspan=3, padx=10, pady=5, sticky='nsew')
    
    violations_columns = ('Протокол', 'Дата', 'Описание')
    violations_tree = ttk.Treeview(violations_frame, columns=violations_columns, show="headings", height=6)
    
    violations_tree.column('Протокол', width=80)
    violations_tree.column('Дата', width=100)
    violations_tree.column('Описание', width=300)
    
    violations_tree.heading('Протокол', text='Протокол')
    violations_tree.heading('Дата', text='Дата')
    violations_tree.heading('Описание', text='Описание')
    
    violation_items = {}
    for violation in driver.get_violations():
        item_id = violations_tree.insert('', END, values=(
            violation.get_protocol_number(),
            violation.get_date(),
            violation.get_description()
        ))
        violation_items[item_id] = violation
    
    violations_tree.pack(side=LEFT, fill=BOTH, expand=True)
    
    violations_scrollbar = ttk.Scrollbar(violations_frame, orient=VERTICAL, command=violations_tree.yview)
    violations_tree.configure(yscrollcommand=violations_scrollbar.set)
    violations_scrollbar.pack(side=RIGHT, fill=Y)

    buttons_frame = Frame(edit_window)
    buttons_frame.grid(row=7, column=0, columnspan=3, pady=20)
    
    def save_driver_changes():
        new_name = entry_name.get().strip()
        new_birth = entry_birth.get().strip()
        
        if not new_name or not new_birth:
            messagebox.showerror("Ошибка", "Имя и дата рождения обязательны")
            return
        
        try:
            datetime.strptime(new_birth, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты. Используйте ГГГГ-ММ-ДД")
            return
        
        if save_driver(driver.get_ID_number(), new_name, new_birth):
            messagebox.showinfo("Успех", "Данные водителя сохранены")
            on_close()
    
    def delete_driver_record():
        confirm = messagebox.askyesno("Подтверждение", 
                                     f"Вы уверены, что хотите удалить водителя {driver.get_fullname()}?\nЭто также удалит все его машины и нарушения.")
        if confirm:
            if delete_driver(driver.get_ID_number()):
                if tree_item:
                    tree.delete(tree_item)
                update_search_table()
                messagebox.showinfo("Успех", "Водитель успешно удален")
                on_close()
    
    def edit_car(event):
        region = cars_tree.identify("region", event.x, event.y)
        if region == "cell":
            item = cars_tree.focus()
            if item in car_items:
                show_car_edit_window(car_items[item], item, cars_tree, driver)
    
    def edit_violation(event):
        region = violations_tree.identify("region", event.x, event.y)
        if region == "cell":
            item = violations_tree.focus()
            if item in violation_items:
                show_violation_edit_window(violation_items[item], item, violations_tree, driver)
    
    cars_tree.bind('<Double-1>', edit_car)
    violations_tree.bind('<Double-1>', edit_violation)
    
    Button(buttons_frame, text="Сохранить", command=save_driver_changes, width=15).pack(side=LEFT, padx=5)
    Button(buttons_frame, text="Удалить", command=delete_driver_record, width=15, bg='#ff6b6b').pack(side=LEFT, padx=5)
    Button(buttons_frame, text="Отмена", command=on_close, width=15).pack(side=LEFT, padx=5)
    
    edit_window.grid_rowconfigure(4, weight=1)
    edit_window.grid_rowconfigure(6, weight=1)
    edit_window.grid_columnconfigure(0, weight=1)
    edit_window.grid_columnconfigure(1, weight=1)
    edit_window.grid_columnconfigure(2, weight=1)

def show_car_edit_window(car, tree_item, tree_widget, driver=None):
    edit_window = Toplevel(window)
    edit_window.geometry('400x400')
    edit_window.title('Редактирование машины')
    edit_window.transient(window)
    edit_window.grab_set()
    
    current_edit_windows.append(edit_window)
    
    def on_close():
        if edit_window in current_edit_windows:
            current_edit_windows.remove(edit_window)
        edit_window.destroy()
    
    edit_window.protocol("WM_DELETE_WINDOW", on_close)
    
    Label(edit_window, text="Номер автомобиля:").grid(row=0, column=0, padx=10, pady=10, sticky='w')
    Label(edit_window, text=car.get_car_number()).grid(row=0, column=1, padx=10, pady=10, sticky='w')
    
    Label(edit_window, text="Марка:").grid(row=1, column=0, padx=10, pady=5, sticky='w')
    entry_brand = Entry(edit_window, width=30)
    entry_brand.insert(0, car.get_brand())
    entry_brand.grid(row=1, column=1, padx=10, pady=5)
    
    Label(edit_window, text="Год выпуска:").grid(row=2, column=0, padx=10, pady=5, sticky='w')
    entry_year = Entry(edit_window, width=30)
    entry_year.insert(0, str(car.get_year()))
    entry_year.grid(row=2, column=1, padx=10, pady=5)
    
    Label(edit_window, text="Цвет:").grid(row=3, column=0, padx=10, pady=5, sticky='w')
    entry_color = Entry(edit_window, width=30)
    entry_color.insert(0, car.get_color())
    entry_color.grid(row=3, column=1, padx=10, pady=5)
    
    Label(edit_window, text="Дата техосмотра (ГГГГ-ММ-ДД):").grid(row=4, column=0, padx=10, pady=5, sticky='w')
    entry_inspection = Entry(edit_window, width=30)
    entry_inspection.insert(0, car.get_last_inspection())
    entry_inspection.grid(row=4, column=1, padx=10, pady=5)
    
    def save_car_changes():
        brand = entry_brand.get().strip()
        year_str = entry_year.get().strip()
        color = entry_color.get().strip()
        inspection = entry_inspection.get().strip()
        
        if not all([brand, year_str, color, inspection]):
            messagebox.showerror("Ошибка", "Все поля обязательны для заполнения")
            return
        
        try:
            year = int(year_str)
            datetime.strptime(inspection, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат года или даты")
            return
        
        if update_car(car.get_car_number(), brand, year, color, inspection):
            if tree_widget:
                tree_widget.item(tree_item, values=(
                    car.get_car_number(),
                    brand,
                    year,
                    color,
                    inspection
                ))
            messagebox.showinfo("Успех", "Данные машины обновлены")
            on_close()
    
    def delete_car_record():
        confirm = messagebox.askyesno("Подтверждение", 
                                     f"Вы уверены, что хотите удалить машину {car.get_car_number()}?")
        if confirm:
            driver_id = driver.get_ID_number() if driver else None
            if delete_car(car.get_car_number(), driver_id):
                if tree_widget and tree_item:
                    tree_widget.delete(tree_item)
                update_table()
                update_search_table()
                messagebox.showinfo("Успех", "Машина успешно удалена")
                on_close()
    
    buttons_frame = Frame(edit_window)
    buttons_frame.grid(row=5, column=0, columnspan=2, pady=20)
    
    Button(buttons_frame, text="Сохранить", command=save_car_changes, width=15).pack(side=LEFT, padx=5)
    Button(buttons_frame, text="Удалить", command=delete_car_record, width=15, bg='#ff6b6b').pack(side=LEFT, padx=5)
    Button(buttons_frame, text="Отмена", command=on_close, width=15).pack(side=LEFT, padx=5)

def show_violation_edit_window(violation, tree_item, tree_widget, driver=None):
    edit_window = Toplevel(window)
    edit_window.geometry('500x450')
    edit_window.title('Редактирование нарушения')
    edit_window.transient(window)
    edit_window.grab_set()
    
    current_edit_windows.append(edit_window)
    
    def on_close():
        if edit_window in current_edit_windows:
            current_edit_windows.remove(edit_window)
        edit_window.destroy()
    
    edit_window.protocol("WM_DELETE_WINDOW", on_close)
    
    Label(edit_window, text="Номер протокола:").grid(row=0, column=0, padx=10, pady=10, sticky='w')
    Label(edit_window, text=str(violation.get_protocol_number())).grid(row=0, column=1, padx=10, pady=10, sticky='w')
    
    Label(edit_window, text="Дата нарушения (ГГГГ-ММ-ДД):").grid(row=1, column=0, padx=10, pady=5, sticky='w')
    entry_date = Entry(edit_window, width=30)
    entry_date.insert(0, violation.get_date())
    entry_date.grid(row=1, column=1, padx=10, pady=5)
    
    Label(edit_window, text="Описание:").grid(row=2, column=0, padx=10, pady=5, sticky='nw')
    entry_description = Text(edit_window, width=30, height=8)
    entry_description.insert('1.0', violation.get_description())
    entry_description.grid(row=2, column=1, padx=10, pady=5)
    
    def save_violation_changes():
        date = entry_date.get().strip()
        description = entry_description.get("1.0", END).strip()
        
        if not all([date, description]):
            messagebox.showerror("Ошибка", "Все поля обязательны для заполнения")
            return
        
        try:
            datetime.strptime(date, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты")
            return
        
        if update_violation(violation.get_protocol_number(), description, date):
            if tree_widget:
                tree_widget.item(tree_item, values=(
                    violation.get_protocol_number(),
                    date,
                    description
                ))
            messagebox.showinfo("Успех", "Данные нарушения обновлены")
            on_close()
    
    def delete_violation_record():
        confirm = messagebox.askyesno("Подтверждение", 
                                     f"Вы уверены, что хотите удалить нарушение №{violation.get_protocol_number()}?")
        if confirm:
            driver_id = driver.get_ID_number() if driver else None
            if delete_violation(violation.get_protocol_number(), driver_id):
                if tree_widget and tree_item:
                    tree_widget.delete(tree_item)
                update_table()
                update_search_table()
                messagebox.showinfo("Успех", "Нарушение успешно удалено")
                on_close()
    
    buttons_frame = Frame(edit_window)
    buttons_frame.grid(row=3, column=0, columnspan=2, pady=20)
    
    Button(buttons_frame, text="Сохранить", command=save_violation_changes, width=15).pack(side=LEFT, padx=5)
    Button(buttons_frame, text="Удалить", command=delete_violation_record, width=15, bg='#ff6b6b').pack(side=LEFT, padx=5)
    Button(buttons_frame, text="Отмена", command=on_close, width=15).pack(side=LEFT, padx=5)

def update_table_item(tree_item, driver):
    tree.item(tree_item, values=driver.get_all())

def update_table():
    for item in tree.get_children():
        tree.delete(item)
    
    for driver in Drivers:
        tree.insert('', END, values=driver.get_all())

def export_to_pdf():
    file_path = filedialog.asksaveasfilename(
        title='Сохранение файла',
        defaultextension='.pdf',
        filetypes=[("PDF files", "*.pdf")],
        initialfile="Register_table.pdf"
    )
    
    if not file_path:
        return
        
    try:        
        pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
        main_font = 'Arial'
        
        doc = SimpleDocTemplate(file_path, pagesize=landscape(A4),
                               topMargin=20*mm, bottomMargin=20*mm,
                               leftMargin=15*mm, rightMargin=15*mm)
        
        data = []
        headers = ['Фамилия Имя Отчество', 'Дата рождения', 'Водительское удостоверение', 'Машины', 'Нарушения']
        data.append(headers)
        
        for item in tree.get_children():
            values = tree.item(item)['values']
            processed_values = []
            for value in values:
                processed_values.append(value)
            data.append(processed_values)
        
        col_widths = [55*mm, 30*mm, 55*mm, 55*mm, 90*mm]
        table = Table(data, colWidths=col_widths, repeatRows=1)
        
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), main_font),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            
            ('ALIGN', (0, 1), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 1), (-1, -1), main_font),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('LINEBELOW', (0, 0), (-1, 0), 1.5, colors.black),
            
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('WORDWRAP', (0, 0), (-1, -1), True),
        ])
        
        table.setStyle(style)
        elements = []
        styles = getSampleStyleSheet()
        title_style = styles['Title']
        title_style.fontName = main_font
        title_style.alignment = 1  # CENTER
        
        title = Paragraph("Реестр транспортных средств ГАИ", title_style)
        elements.append(title)
        elements.append(Spacer(1, 12))
        elements.append(table)
        doc.build(elements)
        
        logger.info(f"PDF экспортирован: {file_path}")
        messagebox.showinfo('Сохранено','Отчёт успешно экспортирован в PDF')
        
    except Exception as e:
        logger.error(f"Ошибка при экспорте PDF: {str(e)}")
        messagebox.showerror('Ошибка', f'Не удалось создать PDF файл: {str(e)}')

def violations_for_period():
    for item in violations_tree.get_children():
        violations_tree.delete(item)
    
    try:
        start_date = start_date_entry.get().strip()
        end_date = end_date_entry.get().strip()
        
        datetime.strptime(start_date, '%Y-%m-%d')
        datetime.strptime(end_date, '%Y-%m-%d')
        
        if start_date > end_date:
            messagebox.showerror("Ошибка", "Начальная дата не может быть больше конечной")
            return
        
        period_violations = []
        for driver in Drivers:
            for violation in driver.get_violations():
                violation_date = violation.get_date()
                if start_date <= violation_date <= end_date:
                    period_violations.append({
                        'driver': driver.get_fullname(),
                        'driver_id': driver.get_ID_number(),
                        'violation': violation,
                        'date': violation_date
                    })
        
        period_violations.sort(key=lambda x: x['date'])
        
        for violation_data in period_violations:
            violations_tree.insert('', END, values=(
                violation_data['driver'],
                violation_data['driver_id'],
                violation_data['violation'].get_protocol_number(),
                violation_data['violation'].get_description(),
                violation_data['date']
            ))
        
        logger.info(f"Поиск нарушений за период: {start_date} - {end_date}. Найдено: {len(period_violations)}")
        
        if not period_violations:
            messagebox.showinfo("Результат", "Нарушений за указанный период не найдено")
            
    except ValueError:
        logger.error("Некорректный формат даты при поиске нарушений")
        messagebox.showerror("Ошибка", "Некорректный формат даты. Используйте формат ГГГГ-ММ-ДД")

def sort(col, reverse):
    l = [(tree.set(k, col), k) for k in tree.get_children("")]
    l.sort(reverse=reverse)
    for index,  (_, k) in enumerate(l):
        tree.move(k, "", index)
    tree.heading(col, command=lambda: sort(col, not reverse))

def Add_Driver():
    add_window = Toplevel(window)
    add_window.geometry('400x250')
    add_window.title('Добавление водителя')
    add_window.transient(window)
    add_window.grab_set()
    
    Label(add_window, text="Фамилия Имя Отчество:").grid(row=0, column=0, padx=10, pady=10, sticky='w')
    entry_name = Entry(add_window, width=30)
    entry_name.grid(row=0, column=1, padx=10, pady=10)
    
    Label(add_window, text="Дата рождения (ГГГГ-ММ-ДД):").grid(row=1, column=0, padx=10, pady=10, sticky='w')
    entry_birth = Entry(add_window, width=30)
    entry_birth.grid(row=1, column=1, padx=10, pady=10)
    
    Label(add_window, text="Номер удостоверения:").grid(row=2, column=0, padx=10, pady=10, sticky='w')
    entry_id = Entry(add_window, width=30)
    entry_id.grid(row=2, column=1, padx=10, pady=10)
    
    def save_new_driver():
        name = entry_name.get().strip()
        birth = entry_birth.get().strip()
        id_str = entry_id.get().strip()
        
        if not all([name, birth, id_str]):
            messagebox.showerror("Ошибка", "Все поля обязательны для заполнения")
            return
        
        try:
            id_num = int(id_str)
            datetime.strptime(birth, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат номера удостоверения или даты")
            return
        
        for driver in Drivers:
            if driver.get_ID_number() == id_num:
                messagebox.showerror("Ошибка", "Водитель с таким номером удостоверения уже существует")
                return
        
        driver, success = add_driver(name, birth, id_num)
        if success:
            tree.insert('', END, values=driver.get_all())
            search_tree.insert('', END, values=driver.get_all())
            messagebox.showinfo("Успех", "Водитель успешно добавлен")
            add_window.destroy()
    
    Button(add_window, text="Добавить", command=save_new_driver, width=15).grid(row=3, column=0, columnspan=2, pady=20)
    Button(add_window, text="Отмена", command=add_window.destroy, width=15).grid(row=4, column=0, columnspan=2)

def Add_Car():
    add_window = Toplevel(window)
    add_window.geometry('450x350')
    add_window.title('Добавление новой машины')
    add_window.transient(window)
    add_window.grab_set()
    
    Label(add_window, text="Водитель:").grid(row=0, column=0, padx=10, pady=10, sticky='w')
    
    drivers_list = [f"{d.get_ID_number()} - {d.get_fullname()}" for d in Drivers]
    selected_driver = StringVar()
    if drivers_list:
        selected_driver.set(drivers_list[0])
    else:
        selected_driver.set("Нет водителей")
        messagebox.showwarning("Предупреждение", "Сначала добавьте водителя")
        add_window.destroy()
        return
    
    driver_combo = ttk.Combobox(add_window, textvariable=selected_driver, 
                               values=drivers_list, state="readonly", width=30)
    driver_combo.grid(row=0, column=1, padx=10, pady=10)
    
    Label(add_window, text="Номер автомобиля:").grid(row=1, column=0, padx=10, pady=5, sticky='w')
    entry_number = Entry(add_window, width=30)
    entry_number.grid(row=1, column=1, padx=10, pady=5)
    
    Label(add_window, text="Марка:").grid(row=2, column=0, padx=10, pady=5, sticky='w')
    entry_brand = Entry(add_window, width=30)
    entry_brand.grid(row=2, column=1, padx=10, pady=5)
    
    Label(add_window, text="Год выпуска:").grid(row=3, column=0, padx=10, pady=5, sticky='w')
    entry_year = Entry(add_window, width=30)
    entry_year.grid(row=3, column=1, padx=10, pady=5)
    
    Label(add_window, text="Цвет:").grid(row=4, column=0, padx=10, pady=5, sticky='w')
    entry_color = Entry(add_window, width=30)
    entry_color.grid(row=4, column=1, padx=10, pady=5)
    
    Label(add_window, text="Дата техосмотра (ГГГГ-ММ-ДД):").grid(row=5, column=0, padx=10, pady=5, sticky='w')
    entry_inspection = Entry(add_window, width=30)
    entry_inspection.grid(row=5, column=1, padx=10, pady=5)
    
    def save_new_car():
        driver_info = selected_driver.get()
        driver_id = int(driver_info.split(" - ")[0])
        
        car_number = entry_number.get().strip()
        brand = entry_brand.get().strip()
        year_str = entry_year.get().strip()
        color = entry_color.get().strip()
        inspection = entry_inspection.get().strip()
        
        if not all([car_number, brand, year_str, color, inspection]):
            messagebox.showerror("Ошибка", "Все поля обязательны для заполнения")
            return
        
        try:
            year = int(year_str)
            datetime.strptime(inspection, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат года или даты")
            return
        
        for car in Cars:
            if car.get_car_number() == car_number:
                messagebox.showerror("Ошибка", "Машина с таким номером уже существует")
                return
        
        car, success = add_car(car_number, brand, year, color, inspection, driver_id)
        if success:
            for driver in Drivers:
                if driver.get_ID_number() == driver_id:
                    update_table()
                    update_search_table()
                    messagebox.showinfo("Успех", "Машина успешно добавлена")
                    add_window.destroy()
                    break
    
    Button(add_window, text="Добавить", command=save_new_car, width=15).grid(row=6, column=0, columnspan=2, pady=20)
    Button(add_window, text="Отмена", command=add_window.destroy, width=15).grid(row=7, column=0, columnspan=2)

def Add_Violation():
    add_window = Toplevel(window)
    add_window.geometry('500x400')
    add_window.title('Добавление нарушения')
    add_window.transient(window)
    add_window.grab_set()
    
    Label(add_window, text="Водитель:").grid(row=0, column=0, padx=10, pady=10, sticky='w')
    
    drivers_list = [f"{d.get_ID_number()} - {d.get_fullname()}" for d in Drivers]
    selected_driver = StringVar()
    if drivers_list:
        selected_driver.set(drivers_list[0])
    else:
        selected_driver.set("Нет водителей")
        messagebox.showwarning("Предупреждение", "Сначала добавьте водителя")
        add_window.destroy()
        return
    
    driver_combo = ttk.Combobox(add_window, textvariable=selected_driver, 
                               values=drivers_list, state="readonly", width=30)
    driver_combo.grid(row=0, column=1, padx=10, pady=10)
    
    Label(add_window, text="Номер протокола:").grid(row=1, column=0, padx=10, pady=5, sticky='w')
    entry_protocol = Entry(add_window, width=30)
    entry_protocol.grid(row=1, column=1, padx=10, pady=5)
    
    Label(add_window, text="Дата нарушения (ГГГГ-ММ-ДД):").grid(row=2, column=0, padx=10, pady=5, sticky='w')
    entry_date = Entry(add_window, width=30)
    entry_date.grid(row=2, column=1, padx=10, pady=5)
    
    Label(add_window, text="Описание:").grid(row=3, column=0, padx=10, pady=5, sticky='nw')
    entry_description = Text(add_window, width=30, height=8)
    entry_description.grid(row=3, column=1, padx=10, pady=5)
    
    def save_new_violation():
        driver_info = selected_driver.get()
        driver_id = int(driver_info.split(" - ")[0])
        
        protocol_str = entry_protocol.get().strip()
        date = entry_date.get().strip()
        description = entry_description.get("1.0", END).strip()
        
        if not all([protocol_str, date, description]):
            messagebox.showerror("Ошибка", "Все поля обязательны для заполнения")
            return
        
        try:
            protocol = int(protocol_str)
            datetime.strptime(date, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат номера протокола или даты")
            return
        
        for violation in Violations:
            if violation.get_protocol_number() == protocol:
                messagebox.showerror("Ошибка", "Нарушение с таким номером протокола уже существует")
                return
        
        violation, success = add_violation(protocol, description, date, driver_id)
        if success:
            for driver in Drivers:
                if driver.get_ID_number() == driver_id:
                    update_table()
                    update_search_table()
                    messagebox.showinfo("Успех", "Нарушение успешно добавлено")
                    add_window.destroy()
                    break
    
    Button(add_window, text="Добавить", command=save_new_violation, width=15).grid(row=4, column=0, columnspan=2, pady=20)
    Button(add_window, text="Отмена", command=add_window.destroy, width=15).grid(row=5, column=0, columnspan=2)

def search():
    search_type = search_type_var.get()
    search_text = search_entry.get().strip().lower()
    
    for item in search_tree.get_children():
        search_tree.delete(item)
    
    if not search_text:
        return
    
    if search_type == "Водители":
        columns = ('Фамилия Имя Отчество', 'Дата рождения', 'Водительское удостоверение', 'Машины', 'Нарушения')
        search_tree.configure(columns=columns, show="headings")
        
        for i, col in enumerate(columns):
            search_tree.heading(f'#{i+1}', text=col)
            search_tree.column(f'#{i+1}', width=150)
        
        results_count = 0
        for driver in Drivers:
            if search_text in driver.get_fullname().lower():
                search_tree.insert('', END, values=driver.get_all())
                results_count += 1
        
        logger.info(f"Поиск водителей по '{search_text}': найдено {results_count} записей")
    
    elif search_type == "Машины":
        columns = ('Номер машины', 'Марка', 'Год', 'Цвет', 'Техосмотр', 'Водитель')
        search_tree.configure(columns=columns, show="headings")
        
        for i, col in enumerate(columns):
            search_tree.heading(f'#{i+1}', text=col)
            search_tree.column(f'#{i+1}', width=120)
        
        results_count = 0
        for car in Cars:
            car_match = (search_text in car.get_car_number().lower() or 
                        search_text in car.get_brand().lower() or 
                        search_text in car.get_color().lower())
            
            if car_match:
                driver_name = ""
                for driver in Drivers:
                    if car in driver.get_cars():
                        driver_name = driver.get_fullname()
                        break
                
                search_tree.insert('', END, values=(
                    car.get_car_number(),
                    car.get_brand(),
                    car.get_year(),
                    car.get_color(),
                    car.get_last_inspection(),
                    driver_name
                ))
                results_count += 1
        
        logger.info(f"Поиск машин по '{search_text}': найдено {results_count} записей")
    
    elif search_type == "Нарушения":
        columns = ('Номер протокола', 'Дата', 'Описание', 'Водитель', 'Номер удостоверения')
        search_tree.configure(columns=columns, show="headings")
        
        for i, col in enumerate(columns):
            search_tree.heading(f'#{i+1}', text=col)
            search_tree.column(f'#{i+1}', width=120)
        
        results_count = 0
        for violation in Violations:
            violation_match = (search_text in str(violation.get_protocol_number()).lower() or 
                             search_text in violation.get_description().lower() or 
                             search_text in violation.get_date().lower())
            
            if violation_match:
                driver_name = ""
                driver_id = ""
                for driver in Drivers:
                    if violation in driver.get_violations():
                        driver_name = driver.get_fullname()
                        driver_id = driver.get_ID_number()
                        break
                
                search_tree.insert('', END, values=(
                    violation.get_protocol_number(),
                    violation.get_date(),
                    violation.get_description(),
                    driver_name,
                    driver_id
                ))
                results_count += 1
        
        logger.info(f"Поиск нарушений по '{search_text}': найдено {results_count} записей")

def update_search_table():
    search_type = search_type_var.get()
    search_text = search_entry.get().strip().lower()
    
    if search_text:
        search()

def search_edit_driver(event):
    region = search_tree.identify("region", event.x, event.y)
    
    if region == "cell":
        item = search_tree.focus()
        values = search_tree.item(item, 'values')
        
        search_type = search_type_var.get()
        
        if search_type == "Водители":
            driver_id = int(values[2])
            driver = None
            for d in Drivers:
                if d.get_ID_number() == driver_id:
                    driver = d
                    break
            
            if driver:
                show_driver_edit_window(driver, None)
        
        elif search_type == "Машины":
            car_number = values[0]
            car = None
            for c in Cars:
                if c.get_car_number() == car_number:
                    car = c
                    break
            
            if car:
                driver = None
                for d in Drivers:
                    if car in d.get_cars():
                        driver = d
                        break
                if driver:
                    show_driver_edit_window(driver, None)
        
        elif search_type == "Нарушения":
            protocol_number = int(values[0])
            violation = None
            for v in Violations:
                if v.get_protocol_number() == protocol_number:
                    violation = v
                    break
            
            if violation:
                driver = None
                for d in Drivers:
                    if violation in d.get_violations():
                        driver = d
                        break
                if driver:
                    show_violation_edit_window(violation, None, None, driver)

window.geometry('1000x700')

tabs = ttk.Notebook(window)  
main_tab = ttk.Frame(tabs)  
tab2 = ttk.Frame(tabs)  
add_tab = ttk.Frame(tabs)
search_tab = ttk.Frame(tabs)
tabs.add(main_tab, text='Реестр')  
tabs.add(tab2, text='Нарушения')  
tabs.add(add_tab, text='Добавить')
tabs.add(search_tab, text='Поиск')
tabs.pack(expand=1, fill='both') 

menu = Menu(window)
file_menu = Menu(tearoff=0)
file_menu.add_command(label='Экспорт в PDF', command=export_to_pdf)
menu.add_cascade(label='Файл', menu=file_menu)
window.config(menu=menu)

Columns = ('Full name', 'Birth date', 'ID number', 'Cars', 'Violations')
tree = ttk.Treeview(main_tab, columns=Columns, show="headings")

tree.column('Full name', width=150, stretch=True)
tree.column('Birth date', width=100, stretch=True) 
tree.column('ID number', width=140, stretch=True)      
tree.column('Cars', width=200, stretch=True)            
tree.column('Violations', width=250, stretch=True)      

tree.heading('Full name', text='Фамилия Имя Отчество', command=lambda: sort(0, False))
tree.heading('Birth date', text='Дата рождения', command=lambda: sort(1, False))
tree.heading('ID number', text='Водительское удостоверение', command=lambda: sort(2, False))
tree.heading('Cars', text='Машины')
tree.heading('Violations', text='Нарушения')

tree.bind('<Double-1>', edit_driver)

tree.grid(row=0, column=0, sticky="nsew")

v_scrollbar = ttk.Scrollbar(main_tab, orient=VERTICAL, command=tree.yview)
tree.configure(yscrollcommand=v_scrollbar.set)
v_scrollbar.grid(row=0, column=1, sticky="ns")

h_scrollbar = ttk.Scrollbar(main_tab, orient=HORIZONTAL, command=tree.xview)
tree.configure(xscrollcommand=h_scrollbar.set)
h_scrollbar.grid(row=1, column=0, sticky="ew")

violations_label = Label(tab2, text='Отчёт о нарушениях за период:')  
violations_label.grid(column=0, row=0, columnspan=4, pady=10, sticky='w')  

start_date_label = Label(tab2, text='Начальная дата (ГГГГ-ММ-ДД):')
start_date_label.grid(column=0, row=1, padx=5, pady=5, sticky='w')
start_date_entry = Entry(tab2, width=15)
start_date_entry.grid(column=1, row=1, padx=5, pady=5)
start_date_entry.insert(0, '2020-01-01')

end_date_label = Label(tab2, text='Конечная дата (ГГГГ-ММ-ДД):')
end_date_label.grid(column=0, row=2, padx=5, pady=5, sticky='w')
end_date_entry = Entry(tab2, width=15)
end_date_entry.grid(column=1, row=2, padx=5, pady=5)
end_date_entry.insert(0, datetime.now().strftime('%Y-%m-%d'))

show_button = Button(tab2, text='Показать нарушения', command=violations_for_period)
show_button.grid(column=0, row=3, columnspan=2, padx=5, pady=10)

violations_columns = ('ФИО водителя', 'Номер удостоверения', 'Номер протокола', 'Описание нарушения', 'Дата')
violations_tree = ttk.Treeview(tab2, columns=violations_columns, show="headings", height=15)

violations_tree.column('ФИО водителя', width=150, stretch=True)
violations_tree.column('Номер удостоверения', width=120, stretch=True)
violations_tree.column('Номер протокола', width=100, stretch=True)
violations_tree.column('Описание нарушения', width=250, stretch=True)
violations_tree.column('Дата', width=100, stretch=True)

violations_tree.heading('ФИО водителя', text='ФИО водителя')
violations_tree.heading('Номер удостоверения', text='Номер удостоверения')
violations_tree.heading('Номер протокола', text='Номер протокола')
violations_tree.heading('Описание нарушения', text='Описание нарушения')
violations_tree.heading('Дата', text='Дата')

violations_tree.grid(row=4, column=0, columnspan=4, padx=5, pady=5, sticky="nsew")

v_scrollbar_violations = ttk.Scrollbar(tab2, orient=VERTICAL, command=violations_tree.yview)
violations_tree.configure(yscrollcommand=v_scrollbar_violations.set)
v_scrollbar_violations.grid(row=4, column=4, sticky="ns")

h_scrollbar_violations = ttk.Scrollbar(tab2, orient=HORIZONTAL, command=violations_tree.xview)
violations_tree.configure(xscrollcommand=h_scrollbar_violations.set)
h_scrollbar_violations.grid(row=5, column=0, columnspan=4, sticky="ew")

add_label = Label(add_tab, text='Добавление новых записей')
add_label.grid(column=0, row=0, columnspan=2, pady=20)

add_driver_btn = Button(add_tab, text='Добавить водителя', command=Add_Driver, width=20, height=2)
add_car_btn = Button(add_tab, text='Добавить машину', command=Add_Car, width=20, height=2)
add_violation_btn = Button(add_tab, text='Добавить нарушение', command=Add_Violation, width=20, height=2)

add_driver_btn.grid(column=0, row=1, padx=20, pady=10, columnspan=2)
add_car_btn.grid(column=0, row=2, padx=20, pady=10, columnspan=2)
add_violation_btn.grid(column=0, row=3, padx=20, pady=10, columnspan=2)

search_label = Label(search_tab, text='Поиск по базе данных')
search_label.grid(row=0, column=0, columnspan=3, pady=10)

search_type_label = Label(search_tab, text='Что ищем:')
search_type_label.grid(row=1, column=0, padx=5, pady=5, sticky='w')

search_type_var = StringVar()
search_type_var.set("Водители")
search_type_combo = ttk.Combobox(search_tab, textvariable=search_type_var, 
                                values=["Водители", "Машины", "Нарушения"], 
                                state="readonly", width=15)
search_type_combo.grid(row=1, column=1, padx=5, pady=5)

search_entry_label = Label(search_tab, text='Поисковый запрос:')
search_entry_label.grid(row=2, column=0, padx=5, pady=5, sticky='w')

search_entry = Entry(search_tab, width=30)
search_entry.grid(row=2, column=1, padx=5, pady=5)

search_button = Button(search_tab, text='Искать', command=search, width=15)
search_button.grid(row=2, column=2, padx=5, pady=5)

search_tree = ttk.Treeview(search_tab, show="headings", height=20)
search_tree.grid(row=3, column=0, columnspan=3, padx=5, pady=5, sticky="nsew")

search_tree.bind('<Double-1>', search_edit_driver)

search_v_scrollbar = ttk.Scrollbar(search_tab, orient=VERTICAL, command=search_tree.yview)
search_tree.configure(yscrollcommand=search_v_scrollbar.set)
search_v_scrollbar.grid(row=3, column=3, sticky="ns")

search_h_scrollbar = ttk.Scrollbar(search_tab, orient=HORIZONTAL, command=search_tree.xview)
search_tree.configure(xscrollcommand=search_h_scrollbar.set)
search_h_scrollbar.grid(row=4, column=0, columnspan=3, sticky="ew")

main_tab.grid_rowconfigure(0, weight=1)
main_tab.grid_columnconfigure(0, weight=1)

tab2.grid_rowconfigure(4, weight=1)
tab2.grid_columnconfigure(0, weight=1)

add_tab.grid_columnconfigure(0, weight=1)
add_tab.grid_columnconfigure(1, weight=1)

search_tab.grid_rowconfigure(3, weight=1)
search_tab.grid_columnconfigure(0, weight=1)
search_tab.grid_columnconfigure(1, weight=1)
search_tab.grid_columnconfigure(2, weight=1)

for driver in Drivers:
    tree.insert('', END, values=driver.get_all())

logger.info("Приложение успешно запущено")
window.mainloop()

for win in current_edit_windows:
    try:
        win.destroy()
    except:
        pass

con.close()
logger.info("Приложение завершено, соединение с БД закрыто")
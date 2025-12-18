from datetime import datetime, timedelta
import re

class ValidationError(Exception):
    def __init__(self, message, field_name=None):
        self.message = message
        self.field_name = field_name
        super().__init__(self.message)

    def __str__(self):
        if self.field_name:
            return f"Ошибка в поле '{self.field_name}': {self.message}"
        return self.message


class EmptyFieldError(ValidationError):
    def __init__(self, field_name):
        super().__init__("Поле не может быть пустым", field_name)


class InvalidDateError(ValidationError):
    def __init__(self, message, field_name=None):
        super().__init__(message, field_name)


class DateFormatError(InvalidDateError):
    def __init__(self, date_str, expected_format="ГГГГ-ММ-ДД"):
        message = f"Неверный формат даты: '{date_str}'. Ожидается: {expected_format}"
        super().__init__(message, "дата")


class BirthDateError(InvalidDateError):
    def __init__(self, birth_date, min_year=1925, min_age=18):
        message = f"Недопустимая дата рождения: {birth_date}. "
        message += f"Дата должна быть не ранее {min_year} года и водитель должен быть не младше {min_age} лет"
        super().__init__(message, "дата рождения")


class CarNumberError(ValidationError):
    def __init__(self, car_number, details=None):
        message = f"Недопустимый номер машины: {car_number}"
        if details:
            message += f". {details}"
        super().__init__(message, "номер машины")


class DriverIDError(ValidationError):
    def __init__(self, driver_id, details=None):
        message = f"Недопустимый номер удостоверения: {driver_id}"
        if details:
            message += f". {details}"
        super().__init__(message, "водительское удостоверение")


class ProtocolNumberError(ValidationError):
    def __init__(self, protocol_number, details=None):
        message = f"Недопустимый номер протокола: {protocol_number}"
        if details:
            message += f". {details}"
        super().__init__(message, "номер протокола")


class FullNameError(ValidationError):
    def __init__(self, full_name, details=None):
        message = f"Недопустимое ФИО: {full_name}"
        if details:
            message += f". {details}"
        super().__init__(message, "ФИО")


class InvalidCarLetterError(CarNumberError):
    def __init__(self, car_number, invalid_letter, allowed_letters):
        message = f"Недопустимая буква '{invalid_letter}' в номере машины. "
        message += f"Разрешены только: {', '.join(sorted(allowed_letters))}"
        super().__init__(car_number, message)


class InvalidNameCharacterError(FullNameError):
    def __init__(self, full_name, invalid_char):
        message = f"Недопустимый символ '{invalid_char}' в ФИО. Можно использовать только буквы и пробелы"
        super().__init__(full_name, message)


class DatabaseError(Exception):
    def __init__(self, operation, details):
        self.operation = operation
        self.details = details
        super().__init__(f"Ошибка БД при операции '{operation}': {details}")


class DuplicateError(DatabaseError):
    def __init__(self, entity_type, identifier):
        message = f"{entity_type} с идентификатором {identifier} уже существует"
        super().__init__("добавление записи", message)


class NotFoundError(DatabaseError):
    def __init__(self, entity_type, identifier):
        message = f"{entity_type} с идентификатором {identifier} не найден"
        super().__init__("поиск записи", message)


class ConnectionError(Exception):
    def __init__(self, message="Ошибка соединения с базой данных"):
        super().__init__(message)


class FileExportError(Exception):
    def __init__(self, file_type, message=""):
        full_message = f"Ошибка экспорта {file_type} файла"
        if message:
            full_message += f": {message}"
        super().__init__(full_message)


class PDFExportError(FileExportError):
    def __init__(self, message=""):
        super().__init__("PDF", message)


class Validator:
    ALLOWED_CAR_LETTERS = set('ETOPAHKXCBM')
    CAR_NUMBER_PATTERN = r'^[A-ZА-Я]{1}\d{3}[A-ZА-Я]{2}\d{2}$'
    PROTOCOL_NUMBER_LENGTH = 9
    DRIVER_ID_LENGTH = 10
    
    @staticmethod
    def validate_non_empty(value, field_name):
        if not value or not str(value).strip():
            raise EmptyFieldError(field_name)
        return str(value).strip()
    
    @staticmethod
    def validate_full_name(full_name):
        full_name = Validator.validate_non_empty(full_name, "ФИО")
        
        for char in full_name:
            if not (char.isalpha() or char.isspace()):
                raise InvalidNameCharacterError(full_name, char)
        
        name_parts = full_name.split()
        formatted_parts = []
        for part in name_parts:
            if part:
                if len(part) > 1:
                    formatted_parts.append(part[0].upper() + part[1:].lower())
                else:
                    formatted_parts.append(part.upper())
            else:
                continue
        
        if not formatted_parts:
            raise FullNameError(full_name, "ФИО должно содержать буквы")
        
        formatted_name = ' '.join(formatted_parts)
        
        words = formatted_name.split()
        if len(words) != 3:
            raise FullNameError(formatted_name, "ФИО должно содержать ровно 3 слова (Фамилия Имя Отчество)")
        
        for i, word in enumerate(words):
            if not word.isalpha():
                word_names = ["Фамилия", "Имя", "Отчество"]
                raise FullNameError(formatted_name, f"{word_names[i]} может содержать только буквы")
        
        for i, word in enumerate(words):
            if len(word) < 2:
                word_names = ["Фамилия", "Имя", "Отчество"]
                raise FullNameError(formatted_name, f"{word_names[i]} должно содержать не менее 2 букв")
        
        if len(words[2]) < 5:
            raise FullNameError(formatted_name, "Отчество должно содержать не менее 5 букв")
        
        return formatted_name
    
    @staticmethod
    def validate_birth_date(birth_date_str):
        birth_date_str = Validator.validate_non_empty(birth_date_str, "дата рождения")
        
        try:
            birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d')
        except ValueError:
            raise DateFormatError(birth_date_str)
        
        if birth_date.year < 1925:
            raise BirthDateError(birth_date_str, min_year=1925, min_age=18)
        
        today = datetime.now()
        min_birth_date = today - timedelta(days=18*365 + 1)
        
        if birth_date > min_birth_date:
            raise BirthDateError(birth_date_str, min_year=1925, min_age=18)
        
        return birth_date_str
    
    @staticmethod
    def validate_car_number(car_number):
        car_number = Validator.validate_non_empty(car_number, "номер машины")

        formatted_number = ''
        for char in car_number:
            if char.isalpha():
                formatted_number += char.upper()
            elif char.isdigit():
                formatted_number += char
            else:
                raise CarNumberError(car_number, "Номер может содержать только буквы и цифры")

        if len(formatted_number) != 8:
            raise CarNumberError(formatted_number, "Номер должен содержать ровно 8 символов (1 буква+3 цифры+2 буквы+2 цифры)")

        if not re.match(Validator.CAR_NUMBER_PATTERN, formatted_number):
            raise CarNumberError(formatted_number, "Неверный формат. Должен быть: 1 буква+3 цифры+2 буквы+2 цифры (пример: A123AA78)")

        letters = ''.join(c for c in formatted_number if c.isalpha())
        for letter in letters:
            if letter.upper() not in Validator.ALLOWED_CAR_LETTERS:
                raise InvalidCarLetterError(
                    formatted_number, 
                    letter, 
                    Validator.ALLOWED_CAR_LETTERS
                )
        
        return formatted_number
    
    @staticmethod
    def validate_driver_id(driver_id):

        driver_id = Validator.validate_non_empty(str(driver_id), "водительское удостоверение")

        if not driver_id.isdigit():
            raise DriverIDError(driver_id, "Должен содержать только цифры")

        if len(driver_id) != Validator.DRIVER_ID_LENGTH:
            raise DriverIDError(driver_id, f"Должен содержать ровно {Validator.DRIVER_ID_LENGTH} цифр")
        
        return int(driver_id)
    
    @staticmethod
    def validate_protocol_number(protocol_number):

        protocol_number = Validator.validate_non_empty(str(protocol_number), "номер протокола")

        if not protocol_number.isdigit():
            raise ProtocolNumberError(protocol_number, "Должен содержать только цифры")

        if len(protocol_number) != Validator.PROTOCOL_NUMBER_LENGTH:
            raise ProtocolNumberError(protocol_number, f"Должен содержать ровно {Validator.PROTOCOL_NUMBER_LENGTH} цифр")
        
        return int(protocol_number)
    
    @staticmethod
    def validate_date_format(date_str, field_name="дата"):
        date_str = Validator.validate_non_empty(date_str, field_name)
        
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return date_str
        except ValueError:
            raise DateFormatError(date_str)
    
    @staticmethod
    def validate_year(year_str, field_name="год"):
        year_str = Validator.validate_non_empty(year_str, field_name)
        
        try:
            year = int(year_str)
            current_year = datetime.now().year
            if year < 1900 or year > current_year:
                raise ValidationError(
                    f"Год должен быть в диапазоне 1900-{current_year}", 
                    field_name
                )
            return year
        except ValueError:
            raise ValidationError("Год должен быть числом", field_name)
    
    @staticmethod
    def validate_driver_data(fullname, birth_day, driver_id):
        formatted_name = Validator.validate_full_name(fullname)
        validated_birth = Validator.validate_birth_date(birth_day)
        validated_id = Validator.validate_driver_id(driver_id)
        
        return formatted_name, validated_birth, validated_id
    
    @staticmethod
    def validate_car_data(car_number, brand, year, color, last_inspection):
        validated_number = Validator.validate_car_number(car_number)
        validated_brand = Validator.validate_non_empty(brand, "марка")
        validated_year = Validator.validate_year(year, "год выпуска")
        validated_color = Validator.validate_non_empty(color, "цвет")
        validated_inspection = Validator.validate_date_format(last_inspection, "дата техосмотра")
        
        return validated_number, validated_brand, validated_year, validated_color, validated_inspection
    
    @staticmethod
    def validate_violation_data(protocol_number, description, date):
        validated_protocol = Validator.validate_protocol_number(protocol_number)
        validated_description = Validator.validate_non_empty(description, "описание")
        validated_date = Validator.validate_date_format(date, "дата нарушения")
        
        return validated_protocol, validated_description, validated_date
    
    @staticmethod
    def handle_validation_error(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except ValidationError as e:
                # логирование ошибки
                raise e
        return wrapper

class MyException:

    @staticmethod
    def handle_database_error(e, context=""):
        if context:
            return f"Ошибка базы данных ({context}): {str(e)}"
        return f"Ошибка базы данных: {str(e)}"
    
    @staticmethod
    def handle_validation_error(e, context=""):
        if context:
            return f"Ошибка валидации данных ({context}): {str(e)}"
        return f"Ошибка валидации данных: {str(e)}"
    
    @staticmethod
    def handle_general_error(e, context=""):
        if context:
            return f"Ошибка ({context}): {str(e)}"
        return f"Ошибка: {str(e)}"
This module allows overriding following settings for user or company:  
- Time format
- Date format
- First day of the week
- Decimal Separator
- Thousands Separator

In Odoo 20.0 the web client shows read-only dates and datetimes according to the
browser locale of the user's language, so the date and time format overrides
apply to the date and time inputs and tooltips, to the widgets that use a
numeric format and to the dates the calendar writes in its notification emails.
The decimal separator, the thousands separator and the first day of the week
apply everywhere. The company values are those of the default company of the
user and are sent to the web client with the session information.

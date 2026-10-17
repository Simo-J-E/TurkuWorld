using System;

namespace TurkuWorld
{
    /// <summary>Turku wall clock, independent of the computer's time zone.</summary>
    public static class TurkuClock
    {
        public static DateTime ToLocal(DateTime utc)
        {
            utc = DateTime.SpecifyKind(utc, DateTimeKind.Utc);
            DateTime start = LastSunday(utc.Year, 3), end = LastSunday(utc.Year, 10);
            return DateTime.SpecifyKind(utc.AddHours(utc >= start && utc < end ? 3 : 2), DateTimeKind.Unspecified);
        }

        static DateTime LastSunday(int year, int month)
        {
            var end = new DateTime(year, month, DateTime.DaysInMonth(year, month), 1, 0, 0, DateTimeKind.Utc);
            return end.AddDays(-(int)end.DayOfWeek);
        }

        public static bool IsNightlifeOpen(DateTime utc)
        {
            int hour = ToLocal(utc).Hour;
            return hour >= 21 || hour < 5;
        }

        public static DateTime EveningUtc(DateTime utc)
        {
            DateTime localEvening = ToLocal(utc).Date.AddHours(22);
            DateTime candidate = DateTime.SpecifyKind(localEvening.AddHours(-2), DateTimeKind.Utc);
            return candidate.AddHours(22 - ToLocal(candidate).Hour);
        }
    }
}
